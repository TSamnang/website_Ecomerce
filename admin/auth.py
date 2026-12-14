from admin import admin_bp
from flask import render_template, request, session, redirect, url_for, make_response, flash
from sqlalchemy import func, or_
from werkzeug.security import check_password_hash
from flask_jwt_extended import unset_jwt_cookies
from extensions import limiter
from models import User
from helper import issue_user_jwt_cookies, revoke_current_jwt
from security_notify import send_security_alert


@admin_bp.get('/login')
@limiter.limit("10 per minute")
def admin_login():
    module = 'login'
    return render_template('admin/admin_login.html', module=module)


@admin_bp.post('/login')
@limiter.limit("5 per minute")
def admin_do_login():
    module = 'login'
    form = request.form
    identifier = (form.get('username') or '').strip()
    password = form.get('password') or ''

    user = User.query.filter(
        or_(
            func.lower(User.username) == identifier.lower(),
            func.lower(User.email) == identifier.lower(),
        )
    ).first()

    if user and check_password_hash(user.password, password):
        if (user.role or '').strip().lower() != 'admin':
            send_security_alert(
                "Unauthorized Admin Login Attempt (Non-Admin Role)",
                {
                    "Username": user.username,
                    "Email": user.email,
                    "Role": user.role,
                    "IP Address": request.remote_addr,
                    "User-Agent": request.headers.get("User-Agent", "Unknown"),
                }
            )
            flash("Access denied. This account does not have admin privileges.", "danger")
            return render_template('admin/admin_login.html', module=module)

        session.clear()
        session['is_login'] = True
        session['user_id'] = user.user_id
        session['username'] = user.username
        session['email'] = user.email
        session['profile_pic'] = user.profile_pic
        session['role'] = 'admin'
        # Also keep storefront user state synced
        session['customer_logged_in'] = True
        session['customer_id'] = user.user_id
        session['customer_name'] = user.username
        session['customer_email'] = user.email
        session['customer_role'] = 'admin'

        send_security_alert(
            "Admin Login Successful",
            {
                "Username": user.username,
                "Email": user.email,
                "IP Address": request.remote_addr,
                "User-Agent": request.headers.get("User-Agent", "Unknown"),
            }
        )

        response = make_response(redirect(url_for('admin_bp.admin_dashboard')))
        issue_user_jwt_cookies(response, user)
        return response

    reason = "Failed Login Attempt (Wrong Password)" if user else "Failed Login Attempt (User Not Found)"
    send_security_alert(
        reason,
        {
            "Username": identifier,
            "IP Address": request.remote_addr,
            "User-Agent": request.headers.get("User-Agent", "Unknown"),
        }
    )
    flash("Invalid username or password.", "danger")
    return render_template('admin/admin_login.html', module=module)


@admin_bp.get('/logout')
def admin_logout():
    revoke_current_jwt()
    session.clear()
    response = make_response(redirect(url_for('admin_bp.admin_login')))
    unset_jwt_cookies(response)
    return response
