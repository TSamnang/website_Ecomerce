from admin import admin_bp
from flask import render_template
from helper import login_required



@admin_bp.route('/orders')
@login_required
def admin_orders():
    module = 'orders'
    return render_template('admin/orders/index.html', module=module)