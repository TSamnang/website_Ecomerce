from front import front_bp
from extensions import db
from models import Product, TokenBlocklist
import os
import time
from werkzeug.utils import secure_filename
from PIL import Image
from functools import wraps
from flask import session, flash, redirect, url_for, request, current_app
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    set_access_cookies,
    set_refresh_cookies,
    unset_jwt_cookies,
    verify_jwt_in_request,
    get_jwt,
    get_jwt_identity,
)


USER_IMG_DIR = os.path.join('static', 'images', 'user')
PRODUCT_IMG_REL_DIR = os.path.join('static', 'images', 'products')
SITE_IMG_REL_DIR = os.path.join('static', 'images', 'site')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
THUMB_MAX_SIZE = (400, 400)   # max dimension for thumbnail
THUMB_QUALITY  = 80           # JPEG quality (80 = 80% quality → ~60-80% smaller)

def calc_totals(cart_list):
    subtotal = 0.0
    for item in cart_list:
        product = get_product_by_id(item.get('id'))
        if product:
            subtotal += product['price'] * int(item.get('qty', 1))
    tax = 0.00
    total = round(subtotal, 2)
    return subtotal, tax, total


def _delete_user_images(filename):
    """Remove both org and thum files given just the stored filename."""
    if not filename:
        return
    org_path  = os.path.join(front_bp.root_path, USER_IMG_DIR, filename)
    thum_name = filename.replace('_org_', '_thum_', 1)
    # thumbnail is always saved as .jpg
    thum_name = thum_name.rsplit('.', 1)[0] + '.jpg'
    thum_path = os.path.join(front_bp.root_path, USER_IMG_DIR, thum_name)
    for path in (org_path, thum_path):
        if os.path.exists(path):
            os.remove(path)


def save_user_images(user_id, file):
    """
    Save two versions of the uploaded image:
      {user_id}_org_{name}  – original quality
      {user_id}_thum_{name} – resized (max 400×400) at JPEG quality 80

    Returns just the original filename (e.g. '3_org_avatar.png'),
    which is what gets stored in the database.
    """
    if not file or file.filename == '':
        return None
    ext = secure_filename(file.filename).rsplit('.', 1)[-1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        return None

    base_name = secure_filename(file.filename)          # e.g. avatar.png
    org_name  = f"{user_id}_org_{base_name}"            # 3_org_avatar.png
    org_path  = os.path.join(USER_IMG_DIR, org_name)

    # Read once into PIL so we can branch to two outputs
    img = Image.open(file.stream)

    # ── Save original ──────────────────────────────────────────
    img_to_save = img.copy()
    if img_to_save.mode in ('RGBA', 'P'):
        img_to_save = img_to_save.convert('RGB')
    save_ext = 'JPEG' if ext in ('jpg', 'jpeg') else ext.upper()
    img_to_save.save(org_path, format=save_ext)

    # ── Save thumbnail (compressed) ───────────────────────────
    thum = img.copy()
    thum.thumbnail(THUMB_MAX_SIZE, Image.LANCZOS)
    if thum.mode in ('RGBA', 'P'):
        thum = thum.convert('RGB')
    # Always save thumbnail as JPEG for best compression
    thum_name = f"{user_id}_thum_{base_name.rsplit('.', 1)[0]}.jpg"
    thum_path = os.path.join(USER_IMG_DIR, thum_name)
    thum.save(thum_path, format='JPEG', quality=THUMB_QUALITY, optimize=True)

    # Return only the filename — the DB stores just the name, not the path
    return org_name

def build_user_jwt_claims(user):
    return {
        "username": user.username,
        "email": user.email,
        "role": (user.role or "customer").strip().lower(),
    }


def issue_user_jwt_cookies(response, user):
    """Create signed JWT access & refresh tokens and attach them as HttpOnly cookies."""
    claims = build_user_jwt_claims(user)
    identity = str(user.user_id)
    access_token = create_access_token(identity=identity, additional_claims=claims)
    refresh_token = create_refresh_token(identity=identity, additional_claims=claims)
    set_access_cookies(response, access_token)
    set_refresh_cookies(response, refresh_token)
    return response


def revoke_current_jwt():
    """Add current JWT (access or refresh if present) to TokenBlocklist."""
    for refresh in (False, True):
        try:
            verify_jwt_in_request(optional=True, refresh=refresh)
            claims = get_jwt()
            jti = claims.get("jti")
            if jti and not TokenBlocklist.query.filter_by(jti=jti).first():
                identity = get_jwt_identity()
                db.session.add(
                    TokenBlocklist(
                        jti=jti,
                        token_type=claims.get("type", "access"),
                        user_id=int(identity) if identity and str(identity).isdigit() else None,
                    )
                )
                db.session.commit()
        except Exception:
            db.session.rollback()


def get_jwt_user():
    """Return authenticated user dict from a valid, non-revoked JWT, or None."""
    try:
        verify_jwt_in_request(optional=True)
        identity = get_jwt_identity()
        if not identity:
            return None
        claims = get_jwt()
        return {
            "id": int(identity) if str(identity).isdigit() else identity,
            "name": claims.get("username") or "User",
            "email": claims.get("email") or "",
            "role": (claims.get("role") or "customer").strip().lower(),
        }
    except Exception:
        return None


def login_required(view):
    """Protect admin dashboard routes: requires valid JWT with role == 'admin'."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        jwt_user = get_jwt_user()
        if jwt_user and jwt_user["role"] == "admin":
            session["is_login"] = True
            session["user_id"] = jwt_user["id"]
            session["username"] = jwt_user["name"]
            session["email"] = jwt_user["email"]
            session["role"] = "admin"
            return view(*args, **kwargs)

        if jwt_user and jwt_user["role"] != "admin":
            flash("Access denied. Administrator privileges are required.", "warning")
            return redirect(url_for("front_bp.homepage"))

        flash("Please log in with an admin account first.", "warning")
        return redirect(url_for("admin_bp.admin_login", next=request.path))

    return wrapped


def customer_login_required(view):
    """Protect storefront checkout & order routes: requires valid JWT."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        jwt_user = get_jwt_user()
        if jwt_user:
            session["customer_logged_in"] = True
            session["customer_id"] = jwt_user["id"]
            session["customer_name"] = jwt_user["name"]
            session["customer_email"] = jwt_user["email"]
            session["customer_role"] = jwt_user["role"]
            return view(*args, **kwargs)

        flash("Please sign in or create an account to proceed to checkout.", "warning")
        next_target = request.path if request.method == "GET" else url_for("front_bp.checkout")
        return redirect(url_for("front_bp.login", next=next_target))

    return wrapped

def get_user_id():
    return session.get("user_id")

def get_username():
    return session.get("username")


def get_all_products():
    return [p.to_dict() for p in Product.query.all()]


def get_product_by_id(product_id):
    try:
        pid = int(product_id)
    except (ValueError, TypeError):
        return None
    product = db.session.get(Product, pid)
    return product.to_dict() if product else None


def get_product_by_category(category):
    rows = Product.query.filter_by(category=category).all()
    return [p.to_dict() for p in rows]


def save_product_image(product_id, file):
    """Save an uploaded product image to static/images/products/ and return its URL path."""
    if not file or not file.filename or '.' not in file.filename:
        return None
    base_name = secure_filename(file.filename)
    if '.' not in base_name:
        return None
    ext = base_name.rsplit('.', 1)[-1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        return None

    target_dir = os.path.join(current_app.root_path, PRODUCT_IMG_REL_DIR)
    os.makedirs(target_dir, exist_ok=True)

    filename = f"product_{product_id}_{base_name}"
    save_path = os.path.join(target_dir, filename)

    img = Image.open(file.stream)
    save_ext = 'JPEG' if ext in ('jpg', 'jpeg') else ext.upper()
    if save_ext == 'JPEG' and img.mode in ('RGBA', 'P'):
        img = img.convert('RGB')
    img.save(save_path, format=save_ext)

    return f"/static/images/products/{filename}"


def delete_product_image(image_url):
    """Remove an uploaded product image stored under /static/images/products/."""
    prefix = "/static/images/products/"
    if not image_url or not image_url.startswith(prefix):
        return
    filename = os.path.basename(image_url)
    path = os.path.join(current_app.root_path, PRODUCT_IMG_REL_DIR, filename)
    if os.path.exists(path):
        os.remove(path)


def save_site_image(file, prefix="site"):
    """Validate and save an uploaded site image to static/images/site/ and return its URL path."""
    if not file or not file.filename or '.' not in file.filename:
        return None
    base_name = secure_filename(file.filename)
    if '.' not in base_name:
        return None
    ext = base_name.rsplit('.', 1)[-1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        return None

    try:
        img = Image.open(file.stream)
        img.verify()
    except Exception:
        return None

    file.stream.seek(0)
    target_dir = os.path.join(current_app.root_path, SITE_IMG_REL_DIR)
    os.makedirs(target_dir, exist_ok=True)

    filename = f"{prefix}_{int(time.time())}_{base_name}"
    save_path = os.path.join(target_dir, filename)
    file.save(save_path)
    return f"/static/images/site/{filename}"


def save_site_logo(file):
    """Validate and save an uploaded store logo to static/images/site/."""
    return save_site_image(file, prefix="logo")


def save_site_hero_image(file):
    """Validate and save an uploaded homepage hero image to static/images/site/."""
    return save_site_image(file, prefix="hero")


def delete_site_logo(logo_url):
    """Remove an uploaded site image stored under /static/images/site/."""
    prefix = "/static/images/site/"
    if not logo_url or not logo_url.startswith(prefix):
        return
    filename = os.path.basename(logo_url)
    path = os.path.join(current_app.root_path, SITE_IMG_REL_DIR, filename)
    if os.path.exists(path):
        os.remove(path)