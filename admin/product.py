from admin import admin_bp
from flask import render_template
from helper import login_required, get_all_products


@admin_bp.route('/products')
@login_required
def admin_products():
    module = 'products'
    return render_template('admin/products/index.html', module=module, products=get_all_products())


