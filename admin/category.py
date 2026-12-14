from admin import admin_bp
from flask import render_template, request, redirect, url_for
from sqlalchemy import func
from extensions import db
from models import Category, Product
from helper import login_required


def _parse_category_form(form):
    """Validate and normalize category form fields; returns (data, error)."""
    name = (form.get("name") or "").strip()
    description = (form.get("description") or "").strip()
    if not name:
        return None, "Category name is required."
    return {"name": name, "description": description}, None


def _category_product_counts():
    """Return {category_name: count} for all products."""
    rows = (
        db.session.query(Product.category, func.count(Product.id))
        .group_by(Product.category)
        .all()
    )
    return {cat: count for cat, count in rows}


@admin_bp.route('/categories')
@login_required
def admin_categories():
    categories = Category.query.order_by(Category.name.asc()).all()
    counts = _category_product_counts()
    items = [
        {**c.to_dict(), "product_count": counts.get(c.name, 0)}
        for c in categories
    ]
    return render_template(
        'admin/categories/index.html',
        module='categories',
        categories=items,
    )


@admin_bp.get('/categories/add')
@login_required
def add_category_page():
    return render_template(
        'admin/categories/add.html',
        module='categories',
        form_data={},
    )


@admin_bp.post('/categories/add')
@login_required
def add_category():
    data, error = _parse_category_form(request.form)
    if error:
        return render_template(
            'admin/categories/add.html',
            module='categories',
            form_data=request.form,
            error=error,
        )

    existing = Category.query.filter(
        func.lower(Category.name) == data["name"].lower()
    ).first()
    if existing:
        return render_template(
            'admin/categories/add.html',
            module='categories',
            form_data=request.form,
            error=f"Category '{data['name']}' already exists.",
        )

    db.session.add(Category(name=data["name"], description=data["description"]))
    db.session.commit()
    return redirect(url_for('admin_bp.admin_categories'))


@admin_bp.get('/categories/edit/<int:category_id>')
@login_required
def edit_category(category_id):
    category = db.session.get(Category, category_id)
    if not category:
        return redirect(url_for('admin_bp.admin_categories'))
    return render_template(
        'admin/categories/edit.html',
        module='categories',
        category=category.to_dict(),
    )


@admin_bp.post('/categories/edit')
@login_required
def update_category():
    try:
        category_id = int(request.form.get('category_id', ''))
    except (ValueError, TypeError):
        return redirect(url_for('admin_bp.admin_categories'))

    category = db.session.get(Category, category_id)
    if not category:
        return redirect(url_for('admin_bp.admin_categories'))

    data, error = _parse_category_form(request.form)
    if error:
        preview = {**category.to_dict(), **request.form, "id": category.id}
        return render_template(
            'admin/categories/edit.html',
            module='categories',
            category=preview,
            error=error,
        )

    duplicate = Category.query.filter(
        func.lower(Category.name) == data["name"].lower(),
        Category.id != category.id,
    ).first()
    if duplicate:
        preview = {**category.to_dict(), **request.form, "id": category.id}
        return render_template(
            'admin/categories/edit.html',
            module='categories',
            category=preview,
            error=f"Category '{data['name']}' already exists.",
        )

    old_name = category.name
    category.name = data["name"]
    category.description = data["description"]
    if old_name != data["name"]:
        Product.query.filter_by(category=old_name).update({"category": data["name"]})

    db.session.commit()
    return redirect(url_for('admin_bp.admin_categories'))


@admin_bp.get('/categories/confirm-delete/<int:category_id>')
@login_required
def confirm_delete_category(category_id):
    category = db.session.get(Category, category_id)
    if not category:
        return redirect(url_for('admin_bp.admin_categories'))
    product_count = Product.query.filter_by(category=category.name).count()
    return render_template(
        'admin/categories/confirm_delete.html',
        module='categories',
        category={**category.to_dict(), "product_count": product_count},
    )


@admin_bp.post('/categories/delete')
@login_required
def delete_category():
    try:
        category_id = int(request.form.get('category_id', ''))
    except (ValueError, TypeError):
        return redirect(url_for('admin_bp.admin_categories'))

    category = db.session.get(Category, category_id)
    if not category:
        return redirect(url_for('admin_bp.admin_categories'))

    product_count = Product.query.filter_by(category=category.name).count()
    if product_count > 0:
        return render_template(
            'admin/categories/confirm_delete.html',
            module='categories',
            category={**category.to_dict(), "product_count": product_count},
            error=f"Cannot delete '{category.name}' while {product_count} product(s) still use it.",
        )

    db.session.delete(category)
    db.session.commit()
    return redirect(url_for('admin_bp.admin_categories'))
