from front import front_bp
from flask import render_template, request, redirect, url_for, current_app
import json
import os
from extensions import db
from models import Product, Order, OrderItem, OrderStatusHistory
from helper import calc_totals


@front_bp.route('/payment', methods=['GET', 'POST'])
def payment():
    cart_list = request.cookies.get('cart_list')
    try:
        cart_list = json.loads(cart_list) if cart_list else []
    except Exception:
        cart_list = []

    subtotal, tax, total = calc_totals(cart_list)

    fname = (request.form.get('fname') or '').strip()
    lname = (request.form.get('lname') or '').strip()
    email = (request.form.get('email') or '').strip()
    phone = (request.form.get('phone') or '').strip()
    address = (request.form.get('address') or '').strip()
    city = (request.form.get('city') or '').strip()
    zip_code = (request.form.get('zip') or '').strip()
    payment_method = (request.form.get('payment_method') or 'KHQR').strip()

    return render_template(
        'front/payment.html',
        total=total,
        fname=fname,
        lname=lname,
        email=email,
        phone=phone,
        address=address,
        city=city,
        zip_code=zip_code,
        payment_method=payment_method,
    )


@front_bp.route('/complete_order', methods=['GET', 'POST'])
def complete_order():
    import requests
    from dotenv import load_dotenv

    fname = (request.form.get('fname') or request.args.get('fname', '')).strip()
    lname = (request.form.get('lname') or request.args.get('lname', '')).strip()
    email = (request.form.get('email') or request.args.get('email', '')).strip()
    phone = (request.form.get('phone') or request.args.get('phone', '')).strip()
    address = (request.form.get('address') or request.args.get('address', '')).strip()
    city = (request.form.get('city') or request.args.get('city', '')).strip()
    zip_code = (request.form.get('zip') or request.args.get('zip', '')).strip()
    payment_method = (
        request.form.get('payment_method')
        or request.args.get('payment_method', 'KHQR')
    ).strip() or 'KHQR'

    # Load cart from cookies
    raw_cookie = request.cookies.get('cart_list')
    try:
        cart_list = json.loads(raw_cookie) if raw_cookie else []
    except Exception:
        cart_list = []

    if not cart_list:
        return redirect(url_for('front_bp.products'))

    # Resolve products from DB & build OrderItem snapshots
    resolved_items = []
    subtotal = 0.0
    for item in cart_list:
        try:
            pid = int(item.get('id'))
            qty = max(1, int(item.get('qty', 1)))
        except (ValueError, TypeError):
            continue
        product = db.session.get(Product, pid)
        if not product:
            continue
        line_total = round(product.price * qty, 2)
        subtotal += line_total
        resolved_items.append((product, qty, line_total))

    if not resolved_items:
        return redirect(url_for('front_bp.products'))

    subtotal = round(subtotal, 2)
    tax = 0.00
    shipping_fee = 0.00
    total = round(subtotal + tax + shipping_fee, 2)

    customer_name = f"{fname} {lname}".strip() or "Guest Customer"

    # Persist real Order + OrderItems + initial status timeline & deduct inventory
    order = Order(
        order_number="TEMP",
        customer_name=customer_name,
        customer_email=email or None,
        customer_phone=phone or None,
        shipping_address=address or "N/A",
        city=city or "N/A",
        zip_code=zip_code or "",
        subtotal=subtotal,
        tax=tax,
        shipping_fee=shipping_fee,
        total=total,
        payment_method=payment_method,
        payment_status="pending",
        status="pending",
        stock_deducted=True,
    )
    db.session.add(order)
    db.session.flush()
    order.order_number = Order.generate_order_number(order.id)

    cart_items_text = []
    for product, qty, line_total in resolved_items:
        db.session.add(
            OrderItem(
                order_id=order.id,
                product_id=product.id,
                product_name=product.name,
                product_image=product.image,
                unit_price=product.price,
                quantity=qty,
                line_total=line_total,
            )
        )
        # Deduct product stock safely
        product.stock = max(0, (product.stock or 0) - qty)
        cart_items_text.append(f"  • {product.name} (x{qty}) - ${line_total:.2f}")

    db.session.add(
        OrderStatusHistory(
            order_id=order.id,
            from_status=None,
            to_status="pending",
            note=f"Order placed online via {payment_method}",
            changed_by="Customer",
        )
    )
    db.session.commit()

    cart_text = "\n".join(cart_items_text) if cart_items_text else "  No items"

    # Send Telegram notification if configured
    load_dotenv(override=True)
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")

    if bot_token and chat_id:
        url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        lines = [
            f"🛒 <b>New Order #{order.order_number}</b>",
            f"👤 Name: {customer_name}",
        ]
        if phone:
            lines.append(f"📞 Phone: {phone}")
        if email:
            lines.append(f"✉️ Email: {email}")
        lines.extend([
            f"📍 Address: {address}",
            f"🏙 City: {city} {zip_code}".strip(),
            f"💳 Payment: {payment_method}",
            f"🧺 Items:\n{cart_text}",
            f"💰 Total: ${total:.2f}",
        ])
        payload = {
            "text": "\n".join(lines),
            "parse_mode": "HTML",
            "chat_id": chat_id,
        }
        try:
            tele_resp = requests.post(url, json=payload, timeout=10)
            if not tele_resp.ok:
                current_app.logger.error(
                    f"Telegram API error ({tele_resp.status_code}): {tele_resp.text}"
                )
        except Exception as e:
            current_app.logger.error(f"Failed to send Telegram notification: {e}")

    response = redirect(url_for('front_bp.order_success', order_number=order.order_number))
    response.set_cookie('cart_list', '', expires=0, path='/')
    return response


@front_bp.get('/order-success/<order_number>')
def order_success(order_number):
    order = Order.query.filter_by(order_number=order_number).first()
    if not order:
        return redirect(url_for('front_bp.products'))
    return render_template('front/order_success.html', order=order)
