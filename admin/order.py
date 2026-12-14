from admin import admin_bp
from flask import render_template, request, redirect, url_for, flash, session
from extensions import db
from models import (
    Order,
    OrderItem,
    OrderStatusHistory,
    Product,
    ORDER_STATUSES,
    PAYMENT_STATUSES,
    PAYMENT_METHODS,
    NEXT_STATUS_FLOW,
    VALID_ORDER_STATUS_KEYS,
    VALID_PAYMENT_STATUS_KEYS,
)
from helper import login_required
from bakong_service import verify_khqr_payment


def _restock_order_items(order):
    """Restore product stock for all items on an order (once)."""
    if not order.stock_deducted:
        return False
    for item in order.items:
        if item.product_id:
            product = db.session.get(Product, item.product_id)
            if product:
                product.stock = (product.stock or 0) + item.quantity
    order.stock_deducted = False
    return True


def _deduct_order_items(order):
    """Deduct product stock for all items on an order (once)."""
    if order.stock_deducted:
        return False
    for item in order.items:
        if item.product_id:
            product = db.session.get(Product, item.product_id)
            if product:
                product.stock = max(0, (product.stock or 0) - item.quantity)
    order.stock_deducted = True
    return True


@admin_bp.route('/orders')
@login_required
def admin_orders():
    orders = Order.query.order_by(Order.created_at.desc(), Order.id.desc()).all()

    status_counts = {key: 0 for key, _ in ORDER_STATUSES}
    total_revenue = 0.0
    paid_revenue = 0.0

    for o in orders:
        if o.status in status_counts:
            status_counts[o.status] += 1
        if o.status not in ('cancelled', 'refunded'):
            total_revenue += o.total
        if o.payment_status == 'paid' and o.status not in ('cancelled', 'refunded'):
            paid_revenue += o.total

    return render_template(
        'admin/orders/index.html',
        module='orders',
        orders=orders,
        status_counts=status_counts,
        total_orders=len(orders),
        total_revenue=round(total_revenue, 2),
        paid_revenue=round(paid_revenue, 2),
        order_statuses=ORDER_STATUSES,
        payment_statuses=PAYMENT_STATUSES,
    )


@admin_bp.get('/orders/create')
@login_required
def admin_order_create_page():
    products = Product.query.order_by(Product.name.asc()).all()
    return render_template(
        'admin/orders/create.html',
        module='orders',
        products=products,
        payment_methods=PAYMENT_METHODS,
        payment_statuses=PAYMENT_STATUSES,
    )


@admin_bp.post('/orders/create')
@login_required
def admin_order_create():
    products = Product.query.order_by(Product.name.asc()).all()

    customer_name = (request.form.get('customer_name') or '').strip()
    customer_email = (request.form.get('customer_email') or '').strip()
    customer_phone = (request.form.get('customer_phone') or '').strip()
    shipping_address = (request.form.get('shipping_address') or '').strip()
    city = (request.form.get('city') or '').strip()
    zip_code = (request.form.get('zip_code') or '').strip()
    payment_method = (request.form.get('payment_method') or 'KHQR').strip()
    payment_status = (request.form.get('payment_status') or 'pending').strip()
    admin_notes = (request.form.get('admin_notes') or '').strip()

    if payment_status not in VALID_PAYMENT_STATUS_KEYS:
        payment_status = 'pending'

    try:
        shipping_fee = max(0.0, float(request.form.get('shipping_fee') or 0))
    except (ValueError, TypeError):
        shipping_fee = 0.0

    product_ids = request.form.getlist('product_id[]')
    quantities = request.form.getlist('quantity[]')

    if not customer_name or not shipping_address or not city:
        return render_template(
            'admin/orders/create.html',
            module='orders',
            products=products,
            payment_methods=PAYMENT_METHODS,
            payment_statuses=PAYMENT_STATUSES,
            error="Customer name, shipping address, and city are required.",
        )

    line_items = []
    subtotal = 0.0
    for pid_raw, qty_raw in zip(product_ids, quantities):
        try:
            pid = int(pid_raw)
            qty = int(qty_raw)
        except (ValueError, TypeError):
            continue
        if qty <= 0:
            continue
        product = db.session.get(Product, pid)
        if not product:
            continue
        line_total = round(product.price * qty, 2)
        subtotal += line_total
        line_items.append((product, qty, line_total))

    if not line_items:
        return render_template(
            'admin/orders/create.html',
            module='orders',
            products=products,
            payment_methods=PAYMENT_METHODS,
            payment_statuses=PAYMENT_STATUSES,
            error="Please add at least one product to the order.",
        )

    subtotal = round(subtotal, 2)
    tax = 0.0
    total = round(subtotal + tax + shipping_fee, 2)
    initial_status = 'confirmed' if payment_status == 'paid' else 'pending'

    order = Order(
        order_number="TEMP",
        customer_name=customer_name,
        customer_email=customer_email or None,
        customer_phone=customer_phone or None,
        shipping_address=shipping_address,
        city=city,
        zip_code=zip_code,
        subtotal=subtotal,
        tax=tax,
        shipping_fee=round(shipping_fee, 2),
        total=total,
        payment_method=payment_method,
        payment_status=payment_status,
        status=initial_status,
        admin_notes=admin_notes or None,
        stock_deducted=True,
    )
    db.session.add(order)
    db.session.flush()
    order.order_number = Order.generate_order_number(order.id)

    for product, qty, line_total in line_items:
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

    admin_user = session.get('username') or 'Admin'
    db.session.add(
        OrderStatusHistory(
            order_id=order.id,
            from_status=None,
            to_status=initial_status,
            note=f"Manual order created ({payment_method}, payment {payment_status})",
            changed_by=admin_user,
        )
    )
    db.session.commit()

    flash(f"Order {order.order_number} created successfully.", "success")
    return redirect(url_for('admin_bp.admin_order_detail', order_id=order.id))


@admin_bp.get('/orders/<int:order_id>')
@login_required
def admin_order_detail(order_id):
    order = db.session.get(Order, order_id)
    if not order:
        flash("Order not found.", "error")
        return redirect(url_for('admin_bp.admin_orders'))

    return render_template(
        'admin/orders/detail.html',
        module='orders',
        order=order,
        order_statuses=ORDER_STATUSES,
        payment_statuses=PAYMENT_STATUSES,
    )


@admin_bp.post('/orders/<int:order_id>/update')
@login_required
def admin_order_update(order_id):
    order = db.session.get(Order, order_id)
    if not order:
        flash("Order not found.", "error")
        return redirect(url_for('admin_bp.admin_orders'))

    new_status = (request.form.get('status') or order.status).strip()
    new_payment_status = (request.form.get('payment_status') or order.payment_status).strip()
    carrier = (request.form.get('carrier') or '').strip()
    tracking_number = (request.form.get('tracking_number') or '').strip()
    admin_notes = (request.form.get('admin_notes') or '').strip()
    status_note = (request.form.get('status_note') or '').strip()

    if new_status not in VALID_ORDER_STATUS_KEYS:
        flash("Invalid order status selected.", "error")
        return redirect(url_for('admin_bp.admin_order_detail', order_id=order.id))

    if new_payment_status not in VALID_PAYMENT_STATUS_KEYS:
        flash("Invalid payment status selected.", "error")
        return redirect(url_for('admin_bp.admin_order_detail', order_id=order.id))

    old_status = order.status
    old_payment = order.payment_status
    old_tracking = order.tracking_number or ''
    old_carrier = order.carrier or ''

    # Refunded order automatically sets payment_status to refunded
    if new_status == 'refunded':
        new_payment_status = 'refunded'

    notes_parts = []
    if status_note:
        notes_parts.append(status_note)

    # Automatic inventory adjustment on cancel/refund or re-open
    if new_status in ('cancelled', 'refunded') and order.stock_deducted:
        if _restock_order_items(order):
            notes_parts.append("Product inventory automatically restocked")
    elif new_status not in ('cancelled', 'refunded') and not order.stock_deducted:
        if _deduct_order_items(order):
            notes_parts.append("Product inventory re-deducted")

    if new_payment_status != old_payment:
        notes_parts.append(f"Payment: {old_payment} -> {new_payment_status}")

    if (carrier != old_carrier or tracking_number != old_tracking) and (carrier or tracking_number):
        tracking_desc = " ".join(part for part in [carrier, tracking_number] if part)
        notes_parts.append(f"Tracking updated: {tracking_desc}")

    order.status = new_status
    order.payment_status = new_payment_status
    order.carrier = carrier or None
    order.tracking_number = tracking_number or None
    order.admin_notes = admin_notes or None

    if new_status != old_status or notes_parts:
        db.session.add(
            OrderStatusHistory(
                order_id=order.id,
                from_status=old_status,
                to_status=new_status,
                note=" | ".join(notes_parts) if notes_parts else f"Status updated to {new_status}",
                changed_by=session.get('username') or 'Admin',
            )
        )

    db.session.commit()
    flash(f"Order {order.order_number} updated.", "success")
    return redirect(url_for('admin_bp.admin_order_detail', order_id=order.id))


@admin_bp.post('/orders/<int:order_id>/advance')
@login_required
def admin_order_advance(order_id):
    order = db.session.get(Order, order_id)
    if not order:
        flash("Order not found.", "error")
        return redirect(url_for('admin_bp.admin_orders'))

    next_step = NEXT_STATUS_FLOW.get(order.status)
    if not next_step:
        flash("This order is already at a final stage.", "error")
        return redirect(request.referrer or url_for('admin_bp.admin_order_detail', order_id=order.id))

    next_status, action_label, _ = next_step
    old_status = order.status
    order.status = next_status

    note = f"{action_label} ({old_status} -> {next_status})"
    # When confirming a delivered COD order, mark payment as paid if still pending
    if next_status == 'delivered' and order.payment_method == 'Cash on Delivery' and order.payment_status == 'pending':
        order.payment_status = 'paid'
        note += " | COD payment collected"

    db.session.add(
        OrderStatusHistory(
            order_id=order.id,
            from_status=old_status,
            to_status=next_status,
            note=note,
            changed_by=session.get('username') or 'Admin',
        )
    )
    db.session.commit()
    flash(f"Order {order.order_number} moved to {next_status.title()}.", "success")

    next_url = request.form.get('next')
    if next_url == 'list':
        return redirect(url_for('admin_bp.admin_orders'))
    return redirect(url_for('admin_bp.admin_order_detail', order_id=order.id))


@admin_bp.post('/orders/<int:order_id>/mark-paid')
@login_required
def admin_order_mark_paid(order_id):
    order = db.session.get(Order, order_id)
    if not order:
        flash("Order not found.", "error")
        return redirect(url_for('admin_bp.admin_orders'))

    if order.payment_status == 'paid':
        flash("Payment is already marked as paid.", "success")
        return redirect(url_for('admin_bp.admin_order_detail', order_id=order.id))

    old_status = order.status
    order.payment_status = 'paid'
    note = f"Payment verified ({order.payment_method})"

    if order.status == 'pending':
        order.status = 'confirmed'
        note += " | Order auto-confirmed"

    db.session.add(
        OrderStatusHistory(
            order_id=order.id,
            from_status=old_status,
            to_status=order.status,
            note=note,
            changed_by=session.get('username') or 'Admin',
        )
    )
    db.session.commit()
    flash(f"Payment confirmed for {order.order_number}.", "success")
    return redirect(url_for('admin_bp.admin_order_detail', order_id=order.id))


@admin_bp.post('/orders/<int:order_id>/verify-bakong')
@login_required
def admin_order_verify_bakong(order_id):
    order = db.session.get(Order, order_id)
    if not order:
        flash("Order not found.", "error")
        return redirect(url_for('admin_bp.admin_orders'))

    if not order.khqr_md5:
        flash("This order has no Bakong KHQR MD5 reference.", "error")
        return redirect(url_for('admin_bp.admin_order_detail', order_id=order.id))

    result = verify_khqr_payment(order.khqr_md5)
    if not result.get("configured"):
        flash(result.get("error") or "BAKONG_TOKEN is not configured in .env.", "error")
        return redirect(url_for('admin_bp.admin_order_detail', order_id=order.id))

    if result.get("paid"):
        old_status = order.status
        order.payment_status = "paid"
        note = f"Payment verified live via Bakong API (MD5: {order.khqr_md5[:10]}...)"
        if order.status == "pending":
            order.status = "confirmed"
            note += " | Order auto-confirmed"
        db.session.add(
            OrderStatusHistory(
                order_id=order.id,
                from_status=old_status,
                to_status=order.status,
                note=note,
                changed_by=session.get('username') or 'Admin',
            )
        )
        db.session.commit()
        flash(f"Bakong confirmed PAID for {order.order_number}!", "success")
    elif result.get("error"):
        flash(f"Bakong API error: {result['error']}", "error")
    else:
        flash(f"Bakong status for {order.order_number}: {result.get('status', 'UNPAID')}.", "error")

    return redirect(url_for('admin_bp.admin_order_detail', order_id=order.id))


@admin_bp.get('/orders/<int:order_id>/invoice')
@login_required
def admin_order_invoice(order_id):
    order = db.session.get(Order, order_id)
    if not order:
        flash("Order not found.", "error")
        return redirect(url_for('admin_bp.admin_orders'))
    return render_template('admin/orders/invoice.html', order=order)


@admin_bp.post('/orders/<int:order_id>/delete')
@login_required
def admin_order_delete(order_id):
    order = db.session.get(Order, order_id)
    if not order:
        flash("Order not found.", "error")
        return redirect(url_for('admin_bp.admin_orders'))

    if order.status not in ('cancelled', 'refunded'):
        flash("Only cancelled or refunded orders can be deleted.", "error")
        return redirect(url_for('admin_bp.admin_order_detail', order_id=order.id))

    order_num = order.order_number
    db.session.delete(order)
    db.session.commit()
    flash(f"Order {order_num} deleted.", "success")
    return redirect(url_for('admin_bp.admin_orders'))
