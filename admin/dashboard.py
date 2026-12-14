from admin import admin_bp
from flask import render_template
from sqlalchemy import func
from extensions import db, limiter
from helper import login_required, get_user_id
from models import Product, Category, User, ErrorLog, Order


@admin_bp.route('/dashboard')
@login_required
@limiter.limit("10 per minute", key_func=get_user_id)
def admin_dashboard():
    products = Product.query.order_by(Product.id.desc()).all()
    categories = Category.query.order_by(Category.name.asc()).all()

    total_products = len(products)
    total_units = sum(p.stock for p in products)
    inventory_value = sum(p.price * p.stock for p in products)
    low_stock_products = sorted(
        [p.to_dict() for p in products if p.stock <= 5],
        key=lambda p: p["stock"],
    )

    cat_rows = (
        db.session.query(Product.category, func.count(Product.id))
        .group_by(Product.category)
        .all()
    )
    cat_counts = {name: count for name, count in cat_rows}
    max_cat_count = max(cat_counts.values(), default=1) or 1

    category_stats = [
        {
            "name": c.name,
            "count": cat_counts.get(c.name, 0),
            "pct": round((cat_counts.get(c.name, 0) / max_cat_count) * 100),
        }
        for c in categories
    ]
    category_stats.sort(key=lambda c: (-c["count"], c["name"]))

    total_users = User.query.count()
    admin_users = User.query.filter_by(role='admin').count()
    error_count = ErrorLog.query.count()
    recent_logs = [
        log.to_dict()
        for log in ErrorLog.query.order_by(ErrorLog.id.desc()).limit(4).all()
    ]

    total_orders = Order.query.count()
    pending_orders = Order.query.filter_by(status='pending').count()
    order_revenue = (
        db.session.query(func.coalesce(func.sum(Order.total), 0.0))
        .filter(Order.status.notin_(['cancelled', 'refunded']))
        .scalar()
        or 0.0
    )
    recent_orders = Order.query.order_by(Order.created_at.desc(), Order.id.desc()).limit(5).all()

    return render_template(
        'admin/dashboard/index.html',
        module='dashboard',
        total_products=total_products,
        total_units=total_units,
        inventory_value=inventory_value,
        low_stock_products=low_stock_products[:5],
        low_stock_count=len(low_stock_products),
        total_categories=len(categories),
        category_stats=category_stats,
        recent_products=[p.to_dict() for p in products[:6]],
        total_users=total_users,
        admin_users=admin_users,
        error_count=error_count,
        recent_logs=recent_logs,
        total_orders=total_orders,
        pending_orders=pending_orders,
        order_revenue=round(order_revenue, 2),
        recent_orders=recent_orders,
    )
