from admin import admin_bp
from product import products as pr
from flask import render_template, session, redirect, url_for
from helper import login_required, get_user_id
from extensions import limiter


@admin_bp.route('/dashboard')
@login_required
@limiter.limit("10 per minute", key_func=get_user_id)
def admin_dashboard():
    module = 'dashboard'
    if not session['is_login']:
        return redirect(url_for('admin_bp.admin_login'))
    return render_template('admin/dashboard/index.html', module=module, products=pr)
