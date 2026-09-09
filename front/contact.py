from front import front_bp
from flask import render_template



@front_bp.route('/contact')
def contact():
    return render_template('front/contact.html')