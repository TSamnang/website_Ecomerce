from api import api_bp
from helper import get_all_products


@api_bp.route('/products')
def products():
    return get_all_products()
