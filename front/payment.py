from front import front_bp
from flask import render_template, request, redirect, url_for
import json
from helper import calc_totals


@front_bp.route('/payment', methods=['GET', 'POST'])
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


@front_bp.post('/complete_order')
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

    response = redirect(url_for('front_bp.products'))
    response.set_cookie('cart_list', '', expires=0)
    return response