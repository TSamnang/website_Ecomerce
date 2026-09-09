from front import front_bp
from flask import render_template


@front_bp.route('/about-us')
def about_us():
    return render_template('front/about_us.html')