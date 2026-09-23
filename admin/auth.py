from admin import admin_bp
from flask import render_template, request, session, redirect, url_for
from sqlalchemy import text
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db, limiter
from security_notify import send_security_alert


@admin_bp.get('/login')
@limiter.limit("10 per minute")
def admin_login():
    module = 'login'
    return render_template('admin/admin_login.html', module=module)

@admin_bp.post('/login')
@limiter.limit("3 per minute")
def admin_do_login():
    module = 'login'
    form = request.form
    username = form.get('username', '').strip()
    password = form.get('password', '')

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

            send_security_alert(
                "Admin Login Successful",
                {
                    "Username": username,
                    "Email": user[2],
                    "IP Address": request.remote_addr,
                    "User-Agent": request.headers.get("User-Agent", "Unknown"),
                }
            )

            return redirect(url_for('admin_bp.admin_dashboard'))
        else:
            send_security_alert(
                "Failed Login Attempt (Wrong Password)",
                {
                    "Username": username,
                    "IP Address": request.remote_addr,
                    "User-Agent": request.headers.get("User-Agent", "Unknown"),
                }
            )
            return render_template('admin/admin_login.html', module=module)
    else:
        send_security_alert(
            "Failed Login Attempt (User Not Found)",
            {
                "Username": username,
                "IP Address": request.remote_addr,
                "User-Agent": request.headers.get("User-Agent", "Unknown"),
            }
        )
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