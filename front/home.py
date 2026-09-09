from front import front_bp
from product import products as pr
from flask import render_template



@front_bp.get('/')
def homepage():
    return render_template('front/homepage.html', products=pr)