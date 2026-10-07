from flask import Flask, render_template, request, session
from config import Config
from front import front_bp
from api import api_bp
from admin import admin_bp
from security_notify import send_security_alert
from extensions import csrf, cors, db, migrate, limiter
app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)
migrate.init_app(app, db)

limiter.init_app(app)
csrf.init_app(app)

cors.init_app(app, resources={
    r"/api/*": {"origins": "http://localhost:4200"}
})


# load model
import models
from models import ErrorLog

with app.app_context():
    db.create_all()

app.register_blueprint(front_bp, url_prefix='/')

app.register_blueprint(api_bp, url_prefix='/api')

app.register_blueprint(admin_bp, url_prefix='/admin')


@app.errorhandler(404)
def page_not_found(e):
    return render_template('error/404error.html'), 404

@app.errorhandler(429)
def ratelimit_handler(e):
    user_id = session.get("user_id")
    username = session.get("username")

    try:
        err_log = ErrorLog(
            user_id=str(user_id) if user_id else None,
            ip_address=request.remote_addr,
            endpoint=request.path,
            method=request.method,
            status_code=429,
            error_type="Rate Limit Exceeded",
            description=f"User ID: {user_id} - " + getattr(e, "description", str(e)) if user_id else getattr(e, "description", str(e)),
            user_agent=request.headers.get("User-Agent", "")[:500]
        )
        db.session.add(err_log)
        db.session.commit()
    except Exception as db_err:
        db.session.rollback()
        print(f"[ErrorLog Save Failed] {db_err}")


    alert_details = {
        "User ID": user_id if user_id else "Guest (Unauthenticated)",
        "Username": username,
        "IP Address": request.remote_addr,
        "Path": request.path,
        "Method": request.method,
        "Details": getattr(e, "description", str(e)),
    }

    send_security_alert("Rate Limit Exceeded (HTTP 429)", alert_details)

    return render_template('error/429error.html'), 429


@app.errorhandler(500)
def internal_server_error(e):
    try:
        err_log = ErrorLog(
            ip_address=request.remote_addr,
            endpoint=request.path,
            method=request.method,
            status_code=500,
            error_type="Internal Server Error",
            description=str(e),
            user_agent=request.headers.get("User-Agent", "")[:500]
        )
        db.session.add(err_log)
        db.session.commit()
    except Exception as db_err:
        db.session.rollback()
        print(f"[ErrorLog Save Failed] {db_err}")

    send_security_alert(
        "Internal Server Error (HTTP 500)",
        {
            "IP Address": request.remote_addr,
            "Path": request.path,
            "Method": request.method,
            "Error": str(e),
        }
    )
    return render_template('error/500error.html'), 500



if __name__ == '__main__':
    app.run(debug=True)
