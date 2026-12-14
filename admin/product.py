from admin import admin_bp
from flask import render_template, request, redirect, url_for
from extensions import db
from models import Product, Category
from helper import (
    login_required,
    get_all_products,
    save_product_image,
    delete_product_image,
)

DEFAULT_PRODUCT_IMAGE = "/static/images/Defualt_pic.png"


def _get_categories():
    """Return sorted category names from the Category table (plus any in Product)."""
    cat_names = [row[0] for row in db.session.query(Category.name).all() if row[0]]
    prod_cats = [row[0] for row in db.session.query(Product.category).distinct().all() if row[0]]
    return sorted(set(cat_names) | set(prod_cats))


def _parse_product_form(form):
    """Validate and normalize product form fields; returns (data, error)."""
    name = (form.get("name") or "").strip()
    category = (form.get("category") or "").strip()
    description = (form.get("description") or "").strip()

    if not name:
        return None, "Product name is required."
    if not category:
        return None, "Category is required."

    try:
        price = float(form.get("price", ""))
        if price < 0:
            raise ValueError
    except (ValueError, TypeError):
        return None, "Price must be a valid non-negative number."

    try:
        stock = int(form.get("stock", ""))
        if stock < 0:
            raise ValueError
    except (ValueError, TypeError):
        return None, "Stock must be a valid non-negative whole number."

    return {
        "name": name,
        "category": category,
        "price": round(price, 2),
        "stock": stock,
        "description": description,
    }, None


@admin_bp.route('/products')
@login_required
def admin_products():
    products = get_all_products()
    categories = sorted({p["category"] for p in products if p.get("category")})
    return render_template(
        'admin/products/index.html',
        module='products',
        products=products,
        categories=categories,
    )


@admin_bp.get('/products/add')
@login_required
def add_product_page():
    return render_template(
        'admin/products/add.html',
        module='products',
        categories=_get_categories(),
        form_data={},
    )


@admin_bp.post('/products/add')
@login_required
def add_product():
    data, error = _parse_product_form(request.form)
    if error:
        return render_template(
            'admin/products/add.html',
            module='products',
            categories=_get_categories(),
            form_data=request.form,
            error=error,
        )

    uploaded = request.files.get('image')
    new_product = Product(
        name=data["name"],
        category=data["category"],
        price=data["price"],
        stock=data["stock"],
        description=data["description"],
        image=DEFAULT_PRODUCT_IMAGE,
    )
    db.session.add(new_product)
    db.session.commit()

    if uploaded and uploaded.filename:
        saved_path = save_product_image(new_product.id, uploaded)
        if not saved_path:
            # Roll back newly inserted record when uploaded file is not an allowed image
            db.session.delete(new_product)
            db.session.commit()
            return render_template(
                'admin/products/add.html',
                module='products',
                categories=_get_categories(),
                form_data=request.form,
                error="Invalid image format. Allowed: png, jpg, jpeg, gif, webp.",
            )
        new_product.image = saved_path
        db.session.commit()

    return redirect(url_for('admin_bp.admin_products'))


@admin_bp.get('/products/edit/<int:product_id>')
@login_required
def edit_product(product_id):
    product = db.session.get(Product, product_id)
    if not product:
        return redirect(url_for('admin_bp.admin_products'))
    return render_template(
        'admin/products/edit.html',
        module='products',
        product=product.to_dict(),
        categories=_get_categories(),
    )


@admin_bp.post('/products/edit')
@login_required
def update_product():
    try:
        product_id = int(request.form.get('product_id', ''))
    except (ValueError, TypeError):
        return redirect(url_for('admin_bp.admin_products'))

    product = db.session.get(Product, product_id)
    if not product:
        return redirect(url_for('admin_bp.admin_products'))

    data, error = _parse_product_form(request.form)
    if error:
        preview = {**product.to_dict(), **request.form, "id": product.id}
        return render_template(
            'admin/products/edit.html',
            module='products',
            product=preview,
            categories=_get_categories(),
            error=error,
        )

    uploaded = request.files.get('image')
    if uploaded and uploaded.filename:
        saved_path = save_product_image(product.id, uploaded)
        if not saved_path:
            preview = {**product.to_dict(), **request.form, "id": product.id}
            return render_template(
                'admin/products/edit.html',
                module='products',
                product=preview,
                categories=_get_categories(),
                error="Invalid image format. Allowed: png, jpg, jpeg, gif, webp.",
            )
        delete_product_image(product.image)
        product.image = saved_path

    product.name = data["name"]
    product.category = data["category"]
    product.price = data["price"]
    product.stock = data["stock"]
    product.description = data["description"]
    db.session.commit()

    return redirect(url_for('admin_bp.admin_products'))


@admin_bp.get('/products/confirm-delete/<int:product_id>')
@login_required
def confirm_delete_product(product_id):
    product = db.session.get(Product, product_id)
    if not product:
        return redirect(url_for('admin_bp.admin_products'))
    return render_template(
        'admin/products/confirm_delete.html',
        module='products',
        product=product.to_dict(),
    )


@admin_bp.post('/products/delete')
@login_required
def delete_product():
    try:
        product_id = int(request.form.get('product_id', ''))
    except (ValueError, TypeError):
        return redirect(url_for('admin_bp.admin_products'))

    product = db.session.get(Product, product_id)
    if product:
        delete_product_image(product.image)
        db.session.delete(product)
        db.session.commit()
    return redirect(url_for('admin_bp.admin_products'))
