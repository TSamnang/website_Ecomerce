from front import front_bp
import json
from flask import render_template, request
from helper import calc_totals, get_product_by_id


@front_bp.route('/checkout')
def checkout():
    cart_list = request.cookies.get('cart_list')
    cart_list = json.loads(cart_list) if cart_list else []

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

    return render_template(
        'front/checkout.html',
        cart_list=cart_list,
        subtotal=subtotal,
        tax=tax,
        total=total
    )