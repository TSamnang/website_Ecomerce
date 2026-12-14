from front import front_bp
from flask import render_template, request, redirect, url_for, session, make_response
from sqlalchemy import func
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import unset_jwt_cookies
from extensions import db, limiter
from models import User, Order
from helper import (
    customer_login_required,
    get_jwt_user,
    issue_user_jwt_cookies,
    revoke_current_jwt,
)


def _safe_next_url(raw_next):
    """Allow only internal relative paths to prevent open redirects."""
    if raw_next and raw_next.startswith('/') and not raw_next.startswith('//'):
        return raw_next
    return ''


def _set_user_sessions(user):
    role = (user.role or 'customer').strip().lower()
    session['customer_logged_in'] = True
    session['customer_id'] = user.user_id
    session['customer_name'] = user.username
    session['customer_email'] = user.email
    session['customer_role'] = role

    if role == 'admin':
        session['is_login'] = True
        session['user_id'] = user.user_id
        session['username'] = user.username
        session['email'] = user.email
        session['profile_pic'] = user.profile_pic
        session['role'] = 'admin'
    else:
        for key in ('is_login', 'user_id', 'username', 'email', 'profile_pic', 'role'):
            session.pop(key, None)


@front_bp.get('/login')
def login():
    next_url = _safe_next_url(request.args.get('next', ''))
    if get_jwt_user():
        return redirect(next_url or url_for('front_bp.homepage'))
    return render_template('front/login.html', next_url=next_url, form_data={})


@front_bp.post('/login')
@limiter.limit("10 per minute")
def do_login():
    email = (request.form.get('email') or '').strip().lower()
    password = request.form.get('password') or ''
    next_url = _safe_next_url(request.form.get('next', ''))

    if not email or not password:
        return render_template(
            'front/login.html',
            next_url=next_url,
            form_data={'email': email},
            error='Please enter both email and password.',
        )

    user = User.query.filter(func.lower(User.email) == email).first()
    if not user or not check_password_hash(user.password, password):
        return render_template(
            'front/login.html',
            next_url=next_url,
            form_data={'email': email},
            error='Invalid email or password.',
        )

    _set_user_sessions(user)
    if request.form.get('remember'):
        session.permanent = True

    response = make_response(redirect(next_url or url_for('front_bp.homepage')))
    issue_user_jwt_cookies(response, user)
    return response


@front_bp.get('/register')
def register():
    next_url = _safe_next_url(request.args.get('next', ''))
    if get_jwt_user():
        return redirect(next_url or url_for('front_bp.homepage'))
    return render_template('front/register.html', next_url=next_url, form_data={})


@front_bp.post('/register')
@limiter.limit("10 per minute")
def do_register():
    fname = (request.form.get('fname') or '').strip()
    lname = (request.form.get('lname') or '').strip()
    email = (request.form.get('email') or '').strip().lower()
    password = request.form.get('password') or ''
    confirm_password = request.form.get('confirm_password') or ''
    next_url = _safe_next_url(request.form.get('next', ''))

    form_data = {'fname': fname, 'lname': lname, 'email': email}

    if not fname or not lname or not email or not password:
        return render_template(
            'front/register.html',
            next_url=next_url,
            form_data=form_data,
            error='All fields are required.',
        )

    if len(password) < 6:
        return render_template(
            'front/register.html',
            next_url=next_url,
            form_data=form_data,
            error='Password must be at least 6 characters long.',
        )

    if password != confirm_password:
        return render_template(
            'front/register.html',
            next_url=next_url,
            form_data=form_data,
            error='Passwords do not match.',
        )

    existing = User.query.filter(func.lower(User.email) == email).first()
    if existing:
        return render_template(
            'front/register.html',
            next_url=next_url,
            form_data=form_data,
            error='An account with this email already exists. Please sign in.',
        )

    full_name = f"{fname} {lname}".strip()
    new_user = User(
        username=full_name,
        email=email,
        password=generate_password_hash(password),
        role='customer',
        profile_pic=None,
    )
    db.session.add(new_user)
    db.session.commit()

    _set_user_sessions(new_user)
    session.permanent = True

    response = make_response(redirect(next_url or url_for('front_bp.homepage')))
    issue_user_jwt_cookies(response, new_user)
    return response


@front_bp.get('/logout')
def logout():
    revoke_current_jwt()
    session.clear()
    response = make_response(redirect(url_for('front_bp.homepage')))
    unset_jwt_cookies(response)
    return response


@front_bp.get('/my-orders')
@customer_login_required
def my_orders():
    jwt_user = get_jwt_user()
    email = ((jwt_user.get('email') if jwt_user else session.get('customer_email')) or '').strip().lower()
    orders = (
        Order.query.filter(func.lower(Order.customer_email) == email)
        .order_by(Order.created_at.desc(), Order.id.desc())
        .all()
        if email
        else []
    )
    return render_template('front/my_orders.html', orders=orders)
