from flask import Flask, render_template, redirect, url_for, request, make_response
from product import products as pr, get_product_by_id, get_product_by_category
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
import json
app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///mydb.sqlite3"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)
migrate = Migrate(app, db)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), nullable=False)
    password = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(120), nullable=False, unique=True)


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


@app.route('/admin/customers')
def admin_customers():
    return render_template('admin/users/customers.html', module='customers')


@app.route('/admin/orders')
def admin_orders():
    return render_template('admin/dashboard/index.html', module='orders', products=pr)


@app.route('/admin/products')
def admin_products():
    return render_template('admin/dashboard/index.html', module='products', products=pr)


if __name__ == '__main__':
    app.run(debug=True)
