from front import front_bp
from flask import render_template, redirect, url_for, request, abort
from helper import get_all_products, get_product_by_category, get_product_by_id



@front_bp.route('/products')
def products():
    return render_template('front/products.html', products=get_all_products())

@front_bp.route('/product_detail/<int:product_id>')
def product_detail(product_id):
    product = get_product_by_id(product_id)
    if not product:
        abort(404)
    related_products = get_product_by_category(product['category'])
    max_stock = max(1, product['stock'])
    qty = max(1, min(request.args.get('qty', 1, type=int), max_stock))
    return render_template(
        'front/product_detail.html',
        products=get_all_products(),
        product=product,
        related_products=related_products,
        qty=qty,
    )

@front_bp.route('/product_detail/<int:product_id>/qty/<action>')
def product_detail_qty(product_id, action):
    product = get_product_by_id(product_id)
    if not product:
        abort(404)
    qty = request.args.get('qty', 1, type=int)
    if action == 'increase':
        qty = min(qty + 1, max(1, product['stock']))
    elif action == 'decrease':
        qty = max(qty - 1, 1)
    return redirect(url_for('front_bp.product_detail', product_id=product_id, qty=qty))