from front import front_bp
from flask import render_template, request, redirect, url_for, make_response, jsonify
import json
from helper import calc_totals, get_product_by_id




@front_bp.route('/cart')
def cart():
    product_id = request.args.get('product_id')

    cart_list = request.cookies.get('cart_list')
    try:
        cart_list = json.loads(cart_list) if cart_list else []
    except Exception:
        cart_list = []

    if product_id:
        qty = max(1, request.args.get('qty', 1, type=int))
        pid_str = str(product_id)

        found = False
        for item in cart_list:
            if str(item.get('id')) == pid_str:
                item['qty'] = int(item.get('qty', 1)) + qty
                found = True
                break
        if not found:
            cart_list.append({
                'id': pid_str,
                'qty': qty
            })

        # Save raw cart and redirect to clean URL
        raw_cart = [
            {'id': str(item['id']), 'qty': int(item['qty'])}
            for item in cart_list
        ]

        response = redirect(url_for('front_bp.cart'))
        response.set_cookie('cart_list', json.dumps(raw_cart), path='/')
        return response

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
    raw_cart = [
        {'id': item['id'], 'qty': item['qty']}
        for item in cart_list
    ]

    subtotal, tax, total = calc_totals(raw_cart)

    response = make_response(
        render_template(
            'front/cart.html',
            cart_list=cart_list,
            subtotal=subtotal,
            tax=tax,
            total=total
        )
    )

    response.set_cookie('cart_list', json.dumps(raw_cart), path='/')
    return response

@front_bp.route('/remove-from-cart/<product_id>')
def remove_from_cart(product_id):
    cart_list = request.cookies.get('cart_list')
    cart_list = json.loads(cart_list) if cart_list else []
    cart_list = [item for item in cart_list if str(item['id']) != str(product_id)]
    response = redirect(url_for('front_bp.cart'))
    response.set_cookie('cart_list', json.dumps(cart_list), path='/')
    return response

@front_bp.route('/update-qty/<product_id>/<action>')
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
    response = redirect(url_for('front_bp.cart'))
    response.set_cookie('cart_list', json.dumps(cart_list), path='/')
    return response


@front_bp.post('/api/add-to-cart')
def add_to_cart_api():
    data = request.get_json(silent=True) or request.form
    product_id = data.get('product_id')
    try:
        qty = max(1, int(data.get('qty', 1)))
    except (ValueError, TypeError):
        qty = 1

    cart_list = request.cookies.get('cart_list')
    try:
        cart_list = json.loads(cart_list) if cart_list else []
    except Exception:
        cart_list = []

    if product_id and get_product_by_id(product_id):
        found = False
        for item in cart_list:
            if str(item.get('id')) == str(product_id):
                item['qty'] = int(item.get('qty', 1)) + qty
                found = True
                break
        if not found:
            cart_list.append({'id': str(product_id), 'qty': qty})

    raw_cart = [{'id': str(item['id']), 'qty': int(item['qty'])} for item in cart_list]
    total_qty = sum(item['qty'] for item in raw_cart)

    resp = jsonify({'success': True, 'cart_count': total_qty, 'product_id': product_id})
    resp.set_cookie('cart_list', json.dumps(raw_cart), path='/')
    return resp
