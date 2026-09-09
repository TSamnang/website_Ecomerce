from front import front_bp
from flask import render_template



@front_bp.route('/login')
def login():
    return render_template('front/login.html')

@front_bp.route('/register')
def register():
    return render_template('front/register.html')