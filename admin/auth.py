from admin import admin_bp
from flask import render_template, request, session, redirect, url_for
from sqlalchemy import text
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db


@admin_bp.get('/login')
def admin_login():
    module = 'login'
    return render_template('admin/admin_login.html', module=module)

@admin_bp.post('/login')
def admin_do_login():
    module = 'login'
    form = request.form
    username = form.get('username').strip()
    password = form.get('password')

    sql  = text("SELECT * FROM user WHERE username = :username")
    user = db.session.execute(sql, {"username": username}).fetchone()

    if user:
        #check password
        if check_password_hash(user[3], password):
            session.clear()
            session['is_login'] = True
            session['user_id'] = user[0]
            session['username'] = user[1]
            session['email'] = user[2]
            session['profile_pic'] = user[4]
            return redirect(url_for('admin_bp.admin_dashboard'))
        else:
            return render_template('admin/admin_login.html', module=module)
    else:
        return render_template('admin/admin_login.html', module=module)





# @app.before_request
# def before_request():
#     path = request.path
#     if 'admin' in path:
#         if session.get('is_login'):
#             return redirect(url_for('admin_dashboard'))
#         else:
#             return redirect(url_for('admin_login'))
#     return None


@admin_bp.get('/logout')
def admin_logout():
    session.clear()
    return redirect(url_for('admin_bp.admin_dashboard'))