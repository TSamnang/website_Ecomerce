from front import front_bp
from flask import render_template, request, redirect, url_for, current_app, jsonify, session, flash
from datetime import datetime
import json
import os
from extensions import db
from models import Product, Order, OrderItem, OrderStatusHistory, SiteSetting
from helper import calc_totals, customer_login_required
from bakong_service import generate_khqr_payment, verify_khqr_payment


@front_bp.route('/payment', methods=['GET', 'POST'])
@customer_login_required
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
    payment_method = 'KHQR'

    khqr_data = None
    if payment_method == 'KHQR' and total > 0:
        try:
            site = SiteSetting.get_settings()
            store_name = site.store_name if site else "TechNova"
        except Exception:
            store_name = "TechNova"

        bill_number = f"INV-{datetime.now().strftime('%y%m%d%H%M%S')}"
        khqr_data = generate_khqr_payment(
            amount_usd=total,
            bill_number=bill_number,
            store_name=store_name,
        )
        if khqr_data.get("md5"):
            session["pending_khqr_md5"] = khqr_data["md5"]
    else:
        session.pop("pending_khqr_md5", None)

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
        khqr=khqr_data,
    )


@front_bp.post('/api/bakong/check-payment')
@customer_login_required
def check_bakong_payment():
    payload = request.get_json(silent=True) or request.form
    md5_hash = (payload.get('md5') or session.get('pending_khqr_md5') or '').strip()
    result = verify_khqr_payment(md5_hash)
    return jsonify(result)


@front_bp.route('/complete_order', methods=['GET', 'POST'])
@customer_login_required
def complete_order():
    import requests
    from dotenv import load_dotenv

    fname = (request.form.get('fname') or request.args.get('fname', '')).strip()
    lname = (request.form.get('lname') or request.args.get('lname', '')).strip()
    email = (request.form.get('email') or request.args.get('email') or session.get('customer_email') or '').strip()
    phone = (request.form.get('phone') or request.args.get('phone', '')).strip()
    address = (request.form.get('address') or request.args.get('address', '')).strip()
    city = (request.form.get('city') or request.args.get('city', '')).strip()
    zip_code = (request.form.get('zip') or request.args.get('zip', '')).strip()
    payment_method = 'KHQR'
    khqr_md5 = (
        request.form.get('khqr_md5')
        or session.get('pending_khqr_md5')
        or ''
    ).strip() or None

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

    # Enforce server-side Bakong KHQR verification (no manual confirmation bypass)
    expected_md5 = (session.get('pending_khqr_md5') or '').strip()
    if not khqr_md5 or (expected_md5 and khqr_md5 != expected_md5):
        flash("Payment session expired or invalid. Please try again.", "warning")
        return redirect(url_for('front_bp.checkout'))

    verify_res = verify_khqr_payment(khqr_md5)
    if not verify_res.get("paid"):
        flash("Payment has not been confirmed by Bakong KHQR yet.", "warning")
        return redirect(url_for('front_bp.checkout'))

    initial_payment_status = "paid"
    initial_order_status = "confirmed"
    timeline_note = f"Paid & verified automatically via Bakong KHQR (MD5: {khqr_md5[:10]}...)"

    # Persist Order + OrderItems + initial status timeline & deduct inventory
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
        payment_status=initial_payment_status,
        khqr_md5=khqr_md5,
        status=initial_order_status,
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
        product.stock = max(0, (product.stock or 0) - qty)
        cart_items_text.append(f"  • {product.name} (x{qty}) - ${line_total:.2f}")

    db.session.add(
        OrderStatusHistory(
            order_id=order.id,
            from_status=None,
            to_status=initial_order_status,
            note=timeline_note,
            changed_by="Bakong KHQR" if initial_payment_status == "paid" else "Customer",
        )
    )
    db.session.commit()
    session.pop("pending_khqr_md5", None)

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
            f"💳 Payment: {payment_method} ({initial_payment_status.upper()})",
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
@customer_login_required
def order_success(order_number):
    order = Order.query.filter_by(order_number=order_number).first()
    if not order:
        return redirect(url_for('front_bp.products'))
    return render_template('front/order_success.html', order=order)
