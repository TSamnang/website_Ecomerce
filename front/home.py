from front import front_bp
from sqlalchemy import func
from extensions import db
from models import Category, Product, User
from helper import get_all_products
from flask import render_template


CATEGORY_PALETTE = [
    ("rgba(0,245,196,0.1)", "rgba(0,245,196,0.2)", "var(--neon)"),
    ("rgba(58,134,255,0.1)", "rgba(58,134,255,0.2)", "var(--blue)"),
    ("rgba(255,77,109,0.1)", "rgba(255,77,109,0.2)", "var(--accent)"),
    ("rgba(245,166,35,0.1)", "rgba(245,166,35,0.2)", "#f5a623"),
]


def _pick_category_icon(name):
    n = (name or "").lower()
    if "laptop" in n or "notebook" in n:
        return "fa-laptop"
    if "desktop" in n or "pc" in n:
        return "fa-desktop"
    if "monitor" in n or "display" in n or "screen" in n:
        return "fa-tv"
    if "keyboard" in n:
        return "fa-keyboard"
    if "mouse" in n:
        return "fa-computer-mouse"
    if "network" in n or "router" in n or "wifi" in n:
        return "fa-wifi"
    if "printer" in n or "print" in n:
        return "fa-print"
    if "ram" in n or "memory" in n:
        return "fa-memory"
    if "storage" in n or "ssd" in n or "hdd" in n or "drive" in n:
        return "fa-hard-drive"
    if "gaming" in n or "game" in n:
        return "fa-gamepad"
    if "component" in n or "cpu" in n or "gpu" in n or "chip" in n:
        return "fa-microchip"
    if "phone" in n or "mobile" in n:
        return "fa-mobile-screen"
    if "audio" in n or "headphone" in n or "speaker" in n:
        return "fa-headphones"
    return "fa-tag"


@front_bp.get('/')
def homepage():
    products = get_all_products()

    # Count products per category from database
    count_rows = (
        db.session.query(Product.category, func.count(Product.id))
        .group_by(Product.category)
        .all()
    )
    counts_map = {cat_name: cnt for cat_name, cnt in count_rows if cat_name}

    # Combine Category table + any distinct Product.category
    db_cat_names = [c.name for c in Category.query.order_by(Category.name.asc()).all() if c.name]
    all_cat_names = sorted(set(db_cat_names) | set(counts_map.keys()))

    home_categories = []
    for idx, cat_name in enumerate(all_cat_names):
        bg, border, color = CATEGORY_PALETTE[idx % len(CATEGORY_PALETTE)]
        home_categories.append({
            "name": cat_name,
            "count": counts_map.get(cat_name, 0),
            "icon": _pick_category_icon(cat_name),
            "bg": bg,
            "border": border,
            "color": color,
        })

    # Order categories with most products first, then alphabetically
    home_categories.sort(key=lambda c: (-c["count"], c["name"]))

    real_stats = {
        "products": len(products),
        "customers": User.query.count(),
        "categories": len(home_categories),
    }

    return render_template(
        'front/homepage.html',
        products=products,
        home_categories=home_categories,
        real_stats=real_stats,
    )
