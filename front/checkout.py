from front import front_bp
import json
from flask import render_template, request, session
from helper import calc_totals, get_product_by_id, customer_login_required


@front_bp.route('/checkout')
@customer_login_required
def checkout():
    cart_list = request.cookies.get('cart_list')
    try:
        cart_list = json.loads(cart_list) if cart_list else []
    except Exception:
        cart_list = []

    # Map display data and drop any deleted/missing products
    valid_cart = []
    for item in cart_list:
        product = get_product_by_id(item.get('id'))
        if not product:
            continue
        item['image'] = product['image']
        item['name'] = product['name']
        item['price'] = product['price']
        item['category'] = product['category']
        item['description'] = product['description']
        valid_cart.append(item)

    cart_list = valid_cart
    raw_cart = [{'id': item['id'], 'qty': item['qty']} for item in cart_list]

    subtotal, tax, total = calc_totals(raw_cart)

    full_name = (session.get('customer_name') or '').strip()
    name_parts = full_name.split(' ', 1)
    prefill_fname = name_parts[0] if name_parts else ''
    prefill_lname = name_parts[1] if len(name_parts) > 1 else ''
    prefill_email = session.get('customer_email') or ''

    return render_template(
        'front/checkout.html',
        cart_list=cart_list,
        subtotal=subtotal,
        tax=tax,
        total=total,
        prefill_fname=prefill_fname,
        prefill_lname=prefill_lname,
        prefill_email=prefill_email,
    )
