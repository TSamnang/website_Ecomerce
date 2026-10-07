from admin import admin_bp
from flask import render_template, session, redirect, url_for, request
from helper import login_required
from extensions import db, limiter
from sqlalchemy import text
from werkzeug.security import generate_password_hash
from helper import save_user_images, _delete_user_images, get_user_id
from sqlalchemy.exc import IntegrityError
from models import User


@admin_bp.route('/user')
@limiter.limit("10 per minute", key_func=get_user_id)
@login_required
def admin_users():
    sql = text("SELECT * FROM user")
    result = db.session.execute(sql)
    rows = [dict(row._mapping) for row in result]
    return render_template('admin/user/users.html', module='user', users=rows)


@admin_bp.get('/user/add')
@login_required
def add_user_page():
    module = 'user'
    return render_template('admin/user/add.html', module=module)


@admin_bp.post('/user/add')
@login_required
def add_user():
    form = request.form
    password = generate_password_hash(form.get('password'))
    new_user = User(
        username    = form.get('username'),
        password    = password,
        email       = form.get('email'),
        profile_pic = '',
        role        = form.get('role', 'user')
    )
    try:
        # Commit first to obtain the auto-increment user_id
        db.session.add(new_user)
        db.session.commit()

        # Now save images using the real user_id
        pic_path = save_user_images(new_user.user_id, request.files.get('profile_pic'))
        if pic_path:
            new_user.profile_pic = pic_path
            db.session.commit()

        return redirect(url_for('admin_bp.admin_users'))
    except IntegrityError:
        db.session.rollback()
        error = f"Email '{form.get('email')}' is already in use. Please choose a different email."
        return render_template('admin/user/add.html', module='user', error=error)


@admin_bp.get('/user/edit/<int:user_id>')
@login_required
def edit_user(user_id):
    module = 'user'
    sql = text("SELECT * FROM user WHERE user_id = :user_id")
    result = db.session.execute(sql, {"user_id": user_id}).fetchone()
    user = None
    if result:
        user=dict(result._mapping)
    else:
        return redirect(url_for('admin_bp.admin_users'))
    return render_template('admin/user/edit.html', module=module, user=user)

@admin_bp.post('/user/edit')
@login_required
def update_user():
    form = request.form
    user = User.query.get(form.get('user_id'))

    user.username = form.get('username')
    user.email    = form.get('email')
    user.role     = form.get('role')

    if form.get('password'):
        user.password = generate_password_hash(form.get('password'))

    uploaded = request.files.get('profile_pic')
    if uploaded and uploaded.filename:
        # Delete old images before saving new ones
        _delete_user_images(user.profile_pic)
        new_pic = save_user_images(user.user_id, uploaded)
        if new_pic:
            user.profile_pic = new_pic

    db.session.commit()
    return redirect(url_for('admin_bp.admin_users'))


@admin_bp.get('/user/confirm-delete/<int:user_id>')
@login_required
def confirm_delete(user_id):
    module = 'user'
    sql = text("SELECT * FROM user WHERE user_id = :user_id")
    result = db.session.execute(sql, {"user_id": user_id}).fetchone()
    user = None
    if result:
        user=dict(result._mapping)
    else:
        return redirect(url_for('admin_bp.admin_users'))
    return render_template('admin/user/confirm_delete.html', module=module, user=user)


@admin_bp.post('/user/delete')
@login_required
def delete_user():
    form = request.form
    user = User.query.get(form.get('user_id'))
    if user:
        # Delete both org and thum images from disk
        _delete_user_images(user.profile_pic)
        db.session.delete(user)
        db.session.commit()
    return redirect(url_for('admin_bp.admin_users'))


