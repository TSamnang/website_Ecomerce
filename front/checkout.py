from front import front_bp
import json
from flask import render_template, request
from product import get_product_by_id
from helper import calc_totals


@front_bp.route('/checkout')
def checkout():
    cart_list = request.cookies.get('cart_list')
    cart_list = json.loads(cart_list) if cart_list else []

    # Save raw cart (id + qty only) to cookie before mapping display data
    raw_cart = [{'id': item['id'], 'qty': item['qty']} for item in cart_list]

    # map display data
    for item in cart_list:
        item['image'] = get_product_by_id(item['id'])['image']
        item['name'] = get_product_by_id(item['id'])['name']
        item['price'] = get_product_by_id(item['id'])['price']
        item['category'] = get_product_by_id(item['id'])['category']
        item['description'] = get_product_by_id(item['id'])['description']

    subtotal, tax, total = calc_totals(raw_cart)

    return render_template(
        'front/checkout.html',
        cart_list=cart_list,
        subtotal=subtotal,
        tax=tax,
        total=total
    )