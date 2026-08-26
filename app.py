import json
from flask import Flask, render_template, redirect, url_for, request, make_response
from product import products as pr, get_product_by_id, get_product_by_category
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
import os, uuid
from werkzeug.security import generate_password_hash
from werkzeug.utils import secure_filename
from PIL import Image



app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///mydb.sqlite3"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
USER_IMG_DIR = os.path.join('static', 'images', 'user')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
THUMB_MAX_SIZE = (400, 400)   # max dimension for thumbnail
THUMB_QUALITY  = 80           # JPEG quality (80 = 80% quality → ~60-80% smaller)


def _delete_user_images(filename):
    """Remove both org and thum files given just the stored filename."""
    if not filename:
        return
    org_path  = os.path.join(app.root_path, USER_IMG_DIR, filename)
    thum_name = filename.replace('_org_', '_thum_', 1)
    # thumbnail is always saved as .jpg
    thum_name = thum_name.rsplit('.', 1)[0] + '.jpg'
    thum_path = os.path.join(app.root_path, USER_IMG_DIR, thum_name)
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

db = SQLAlchemy(app)
migrate = Migrate(app, db)


@app.template_filter('thum_pic')
def thum_pic_filter(filename):
    """Convert an original filename to its thumbnail filename.
    e.g. '3_org_avatar.png' → '3_thum_avatar.jpg'
    """
    if not filename or '_org_' not in filename:
        return filename
    name_no_ext = filename.rsplit('.', 1)[0]                 # 3_org_avatar
    return name_no_ext.replace('_org_', '_thum_', 1) + '.jpg'  # 3_thum_avatar.jpg



class User(db.Model):
    user_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    profile_pic = db.Column(db.String)
    username = db.Column(db.String(80), nullable=False)
    password = db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(120), nullable=False, unique=True)
    role = db.Column(db.String(80), nullable=False)


@app.route('/')
def root():
    return redirect(url_for('homepage'))
@app.route('/homepage')
def homepage():
    return render_template('front/homepage.html', products=pr)

@app.route('/products')
def products():
    return render_template('front/products.html', products=pr)

@app.route('/product_detail/<int:product_id>')
def product_detail(product_id):
    product = get_product_by_id(product_id)
    related_products = get_product_by_category(product['category'])
    qty = max(1, min(request.args.get('qty', 1, type=int), product['stock']))
    return render_template('front/product_detail.html', products=pr, product=product, related_products=related_products, qty=qty)

@app.route('/product_detail/<int:product_id>/qty/<action>')
def product_detail_qty(product_id, action):
    product = get_product_by_id(product_id)
    qty = request.args.get('qty', 1, type=int)
    if action == 'increase':
        qty = min(qty + 1, product['stock'])
    elif action == 'decrease':
        qty = max(qty - 1, 1)
    return redirect(url_for('product_detail', product_id=product_id, qty=qty))

@app.route('/about-us')
def about_us():
    return render_template('front/about_us.html')

@app.route('/contact')
def contact():
    return render_template('front/contact.html')


def calc_totals(cart_list):
    subtotal = sum(get_product_by_id(item['id'])['price'] * item['qty'] for item in cart_list)
    tax      = 0.00
    total    = round(subtotal, 2)
    return subtotal, tax, total

@app.route('/cart')
def cart():
    product_id = request.args.get('product_id')

    cart_list = request.cookies.get('cart_list')
    cart_list = json.loads(cart_list) if cart_list else []


    if product_id:
        qty = max(1, request.args.get('qty', 1, type=int))
        duplicate_product_id = [item['id'] for item in cart_list]
        if product_id in duplicate_product_id:
            for item in cart_list:
                if item['id'] == product_id:
                    item['qty'] += qty
        else:
            cart_list.append({'id': product_id, 'qty': qty})
        
        # Save raw cart and redirect to clean URL to prevent refresh duplicate issues
        raw_cart = [{'id': item['id'], 'qty': item['qty']} for item in cart_list]
        response = redirect(url_for('cart'))
        response.set_cookie('cart_list', json.dumps(raw_cart))
        return response

    # Save raw cart (id + qty only) to cookie before mapping display data
    raw_cart = [{'id': item['id'], 'qty': item['qty']} for item in cart_list]

    # map display data
    for item in cart_list:
        item['image']       = get_product_by_id(item['id'])['image']
        item['name']        = get_product_by_id(item['id'])['name']
        item['price']       = get_product_by_id(item['id'])['price']
        item['category']    = get_product_by_id(item['id'])['category']
        item['description'] = get_product_by_id(item['id'])['description']

    subtotal, tax, total = calc_totals(raw_cart)

    response = make_response(render_template(
        'front/cart.html',
        cart_list=cart_list,
        subtotal=subtotal,
        tax=tax,
        total=total
    ))
    response.set_cookie('cart_list', json.dumps(raw_cart))
    return response

@app.route('/remove-from-cart/<product_id>')
def remove_from_cart(product_id):
    cart_list = request.cookies.get('cart_list')
    cart_list = json.loads(cart_list) if cart_list else []
    cart_list = [item for item in cart_list if str(item['id']) != str(product_id)]
    response = redirect(url_for('cart'))
    response.set_cookie('cart_list', json.dumps(cart_list))
    return response

@app.route('/update-qty/<product_id>/<action>')
def update_qty(product_id, action):
    cart_list = request.cookies.get('cart_list')
    cart_list = json.loads(cart_list) if cart_list else []
    for item in cart_list:
        if str(item['id']) == str(product_id):
            if action == 'increase':
                item['qty'] += 1
            elif action == 'decrease':
                item['qty'] = max(1, item['qty'] - 1)
            break
    response = redirect(url_for('cart'))
    response.set_cookie('cart_list', json.dumps(cart_list))
    return response

@app.route('/checkout')
def checkout():
    cart_list = request.cookies.get('cart_list')
    cart_list = json.loads(cart_list) if cart_list else []
    
    # Save raw cart (id + qty only) to cookie before mapping display data
    raw_cart = [{'id': item['id'], 'qty': item['qty']} for item in cart_list]
    
    # map display data
    for item in cart_list:
        item['image']       = get_product_by_id(item['id'])['image']
        item['name']        = get_product_by_id(item['id'])['name']
        item['price']       = get_product_by_id(item['id'])['price']
        item['category']    = get_product_by_id(item['id'])['category']
        item['description'] = get_product_by_id(item['id'])['description']
        
    subtotal, tax, total = calc_totals(raw_cart)
    
    return render_template(
        'front/checkout.html',
        cart_list=cart_list,
        subtotal=subtotal,
        tax=tax,
        total=total
    )

@app.route('/payment', methods=['GET', 'POST'])
def payment():
    cart_list = request.cookies.get('cart_list')
    cart_list = json.loads(cart_list) if cart_list else []
    subtotal, tax, total = calc_totals(cart_list)
    
    fname = request.form.get('fname', '')
    lname = request.form.get('lname', '')
    address = request.form.get('address', '')
    city = request.form.get('city', '')
    zip_code = request.form.get('zip', '')
    payment_method = request.form.get('payment_method', '')
    
    return render_template(
        'front/payment.html', 
        total=total,
        fname=fname,
        lname=lname,
        address=address,
        city=city,
        zip_code=zip_code,
        payment_method=payment_method
    )

@app.post('/complete_order')
def complete_order():
    import requests
    
    fname = request.form.get('fname', '')
    lname = request.form.get('lname', '')
    address = request.form.get('address', '')
    city = request.form.get('city', '')
    zip_code = request.form.get('zip', '')
    payment_method = request.form.get('payment_method', '')

    # Load cart from cookies
    cart_list = request.cookies.get('cart_list')
    cart_list = json.loads(cart_list) if cart_list else []
    
    # Calculate subtotal, tax, total
    subtotal, tax, total = calc_totals(cart_list)
    
    # Build a text block detailing the items in the cart
    cart_items_text = []
    for item in cart_list:
        product_detail = get_product_by_id(item['id'])
        if product_detail:
            item_name = product_detail['name']
            item_price = product_detail['price']
            item_qty = item['qty']
            cart_items_text.append(f"  • {item_name} (x{item_qty}) - ${item_price * item_qty}")
        else:
            cart_items_text.append(f"  • Product #{item['id']} (x{item['qty']})")
            
    cart_text = "\n".join(cart_items_text) if cart_items_text else "  No items"

    # Send notify to telegram
    bot_token = "8637111288:AAGJsNI3dQk6B85myk3nX2B0Vw3KhezYKHA"
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"

    message = {}
    message['header'] = f"🛒 <b>New Order</b>\n"
    message['name'] = f"👤 Name: {fname} {lname}\n"
    message['address'] = f"📍 Address: {address}\n"
    message['city_zip'] = f"🏙 City: {city} {zip_code}\n"
    message['payment'] = f"💳 Payment: KHQR\n"
    message['cart'] = f"🧺 Cart:\n{cart_text}\n"
    message['total'] = f"💰 Total: ${total:.2f}\n"

    message_text = "\n".join(message.values())

    payload = {
        "text": message_text,
        "parse_mode": "HTML",
        "chat_id": "@SV26_TechNova",
        "disable_web_page_preview": False,
        "disable_notification": False,
        "reply_to_message_id": None
    }
    headers = {
        "accept": "application/json",
        "User-Agent": "Telegram Bot SDK - (https://github.com/irazasyed/telegram-bot-sdk)",
        "content-type": "application/json"
    }

    response = requests.post(url, json=payload, headers=headers)

    response = redirect(url_for('products'))
    response.set_cookie('cart_list', '', expires=0)
    return response

@app.route('/login')
def login():
    return render_template('front/login.html')

@app.route('/register')
def register():
    return render_template('front/register.html')


@app.route('/admin/dashboard')
def admin_dashboard():
    module = 'dashboard'
    return render_template('admin/dashboard/index.html', module=module, products=pr)


@app.route('/admin/user')
def admin_users():
    sql = text("SELECT * FROM user")
    result = db.session.execute(sql)
    rows = [dict(row._mapping) for row in result]
    return render_template('admin/user/users.html', module='user', users=rows)


@app.get('/admin/user/add')
def add_user_page():
    module = 'user'
    return render_template('admin/user/add.html', module=module)


@app.post('/admin/user/add')
def add_user():
    form = request.form
    password = generate_password_hash(form.get('password'))
    new_user = User(
        username    = form.get('username'),
        password    = password,
        email       = form.get('email'),
        profile_pic = '',
        role        = form.get('role', 'user')
    )
    try:
        # Commit first to obtain the auto-increment user_id
        db.session.add(new_user)
        db.session.commit()

        # Now save images using the real user_id
        pic_path = save_user_images(new_user.user_id, request.files.get('profile_pic'))
        if pic_path:
            new_user.profile_pic = pic_path
            db.session.commit()

        return redirect(url_for('admin_users'))
    except IntegrityError:
        db.session.rollback()
        error = f"Email '{form.get('email')}' is already in use. Please choose a different email."
        return render_template('admin/user/add.html', module='user', error=error)


@app.get('/admin/user/edit/<int:user_id>')
def edit_user(user_id):
    module = 'user'
    sql = text("SELECT * FROM user WHERE user_id = :user_id")
    result = db.session.execute(sql, {"user_id": user_id}).fetchone()
    user = None
    if result:
        user=dict(result._mapping)
    else:
        return redirect(url_for('admin_users'))
    return render_template('admin/user/edit.html', module=module, user=user)

@app.post('/admin/user/edit')
def update_user():
    form = request.form
    user = User.query.get(form.get('user_id'))

    user.username = form.get('username')
    user.email    = form.get('email')
    user.role     = form.get('role')

    if form.get('password'):
        user.password = generate_password_hash(form.get('password'))

    uploaded = request.files.get('profile_pic')
    if uploaded and uploaded.filename:
        # Delete old images before saving new ones
        _delete_user_images(user.profile_pic)
        new_pic = save_user_images(user.user_id, uploaded)
        if new_pic:
            user.profile_pic = new_pic

    db.session.commit()
    return redirect(url_for('admin_users'))


@app.get('/admin/user/confirm-delete/<int:user_id>')
def confirm_delete(user_id):
    module = 'user'
    sql = text("SELECT * FROM user WHERE user_id = :user_id")
    result = db.session.execute(sql, {"user_id": user_id}).fetchone()
    user = None
    if result:
        user=dict(result._mapping)
    else:
        return redirect(url_for('admin_users'))
    return render_template('admin/user/confirm_delete.html', module=module, user=user)


@app.post('/admin/user/delete')
def delete_user():
    form = request.form
    user = User.query.get(form.get('user_id'))
    if user:
        # Delete both org and thum images from disk
        _delete_user_images(user.profile_pic)
        db.session.delete(user)
        db.session.commit()
    return redirect(url_for('admin_users'))

@app.route('/admin/orders')
def admin_orders():
    module = 'orders'
    return render_template('admin/orders/index.html', module=module)


@app.route('/admin/products')
def admin_products():
    module = 'products'
    return render_template('admin/products/index.html', module=module)


if __name__ == '__main__':
    app.run(debug=True)
