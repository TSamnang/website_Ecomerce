from front import front_bp
from helper import get_all_products
from flask import render_template



@front_bp.get('/')
def homepage():
    return render_template('front/homepage.html', products=get_all_products())