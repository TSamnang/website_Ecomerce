from admin import admin_bp
from flask import render_template, request, redirect, url_for, jsonify
from helper import login_required, get_user_id
from extensions import db, limiter
from models import ErrorLog
from datetime import datetime, date
from sqlalchemy import or_, desc, func


@admin_bp.route('/error-log', methods=['GET'])
@admin_bp.route('/error_log', methods=['GET'])
@login_required
@limiter.limit("10 per minute", key_func=get_user_id)
def admin_error_log():
    module = 'error_log'
    query = ErrorLog.query

    search = request.args.get('q', '').strip()
    status_filter = request.args.get('status', '').strip()

    if search:
        query = query.filter(
            or_(
                ErrorLog.user_id.ilike(f"%{search}%"),
                ErrorLog.username.ilike(f"%{search}%"),
                ErrorLog.ip_address.ilike(f"%{search}%"),
                ErrorLog.endpoint.ilike(f"%{search}%"),
                ErrorLog.error_type.ilike(f"%{search}%"),
                ErrorLog.description.ilike(f"%{search}%"),
                ErrorLog.method.ilike(f"%{search}%")
            )
        )

    if status_filter:
        try:
            status_code = int(status_filter)
            query = query.filter(ErrorLog.status_code == status_code)
        except ValueError:
            pass

    # Sort latest entries first
    logs = query.order_by(desc(ErrorLog.id)).all()

    # Calculate summary metrics
    total_logs = ErrorLog.query.count()
    ratelimit_logs = ErrorLog.query.filter_by(status_code=429).count()
    unique_ips = db.session.query(func.count(func.distinct(ErrorLog.ip_address))).scalar() or 0

    # Today's incidents count
    today_start = datetime.combine(date.today(), datetime.min.time())
    today_logs = ErrorLog.query.filter(ErrorLog.created_at >= today_start).count()

    return render_template(
        'admin/error_log/index.html',
        module=module,
        logs=logs,
        total_logs=total_logs,
        ratelimit_logs=ratelimit_logs,
        unique_ips=unique_ips,
        today_logs=today_logs,
        search=search,
        status_filter=status_filter
    )


@admin_bp.get('/error-log/detail/<int:log_id>')
@login_required
def get_error_log_detail(log_id):
    log_item = ErrorLog.query.get_or_404(log_id)
    return jsonify(log_item.to_dict())


@admin_bp.post('/error-log/delete/<int:log_id>')
@login_required
def delete_error_log(log_id):
    log_item = ErrorLog.query.get_or_404(log_id)
    db.session.delete(log_item)
    db.session.commit()
    return redirect(url_for('admin_bp.admin_error_log'))


@admin_bp.post('/error-log/clear')
@login_required
def clear_error_logs():
    ErrorLog.query.delete()
    db.session.commit()
    return redirect(url_for('admin_bp.admin_error_log'))
