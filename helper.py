from front import front_bp
from extensions import db
from models import Product
import os
import time
from werkzeug.utils import secure_filename
from PIL import Image
from functools import wraps
from flask import session, flash, redirect, url_for, request, current_app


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

def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("is_login"):
            flash("Please log in first.", "warning")
            return redirect(url_for("admin_bp.admin_login", next=request.path))
        return view(*args, **kwargs)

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