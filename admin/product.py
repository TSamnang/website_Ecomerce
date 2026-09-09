from admin import admin_bp
from flask import render_template
from helper import login_required


@admin_bp.route('/products')
@login_required
def admin_products():
    module = 'products'
    return render_template('admin/products/index.html', module=module)