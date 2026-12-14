import json
from flask import Blueprint, request, session

front_bp = Blueprint('front_bp', __name__, template_folder='templates')


@front_bp.context_processor
def inject_cart_count():
    from helper import get_jwt_user

    cart_list = request.cookies.get('cart_list')
    try:
        cart_list = json.loads(cart_list) if cart_list else []
        total_items = sum(int(item.get('qty', 1)) for item in cart_list)
    except Exception:
        total_items = 0

    current_customer = get_jwt_user()

    return dict(cart_count=total_items, current_customer=current_customer)

from . import home
from . import product
from . import cart
from . import user
from . import checkout
from . import payment
from . import obtimize_image
from . import aboutus
from . import contact
