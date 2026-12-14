from flask import Flask, render_template, request, session, jsonify, redirect, url_for
from config import Config
from front import front_bp
from api import api_bp
from admin import admin_bp
from security_notify import send_security_alert
from extensions import csrf, cors, db, migrate, limiter, jwt
app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)
migrate.init_app(app, db)



limiter.init_app(app)
csrf.init_app(app)
jwt.init_app(app)

cors.init_app(app, resources={
    r"/api/*": {"origins": "http://localhost:4200"}
})


# load model
import models
from models import ErrorLog, SiteSetting, Order, TokenBlocklist


@jwt.token_in_blocklist_loader
def check_if_token_revoked(jwt_header, jwt_payload):
    jti = jwt_payload.get("jti")
    if not jti:
        return True
    try:
        return TokenBlocklist.query.filter_by(jti=jti).first() is not None
    except Exception:
        return False


def _jwt_error_response(message, status_code=401):
    if request.path.startswith("/api/"):
        return jsonify({"error": message}), status_code
    if request.path.startswith("/admin"):
        return redirect(url_for("admin_bp.admin_login"))
    return redirect(url_for("front_bp.login", next=request.path))


@jwt.expired_token_loader
def expired_token_callback(jwt_header, jwt_payload):
    return _jwt_error_response("Token has expired. Please sign in again.", 401)


@jwt.invalid_token_loader
def invalid_token_callback(error):
    return _jwt_error_response("Invalid authentication token.", 401)


@jwt.unauthorized_loader
def missing_token_callback(error):
    return _jwt_error_response("Authentication token is required.", 401)


@jwt.revoked_token_loader
def revoked_token_callback(jwt_header, jwt_payload):
    return _jwt_error_response("Token has been revoked. Please sign in again.", 401)


@app.context_processor
def inject_site_settings():
    site = None
    pending_orders_count = 0
    try:
        site = SiteSetting.get_settings()
    except Exception:
        site = None
    try:
        pending_orders_count = Order.query.filter_by(status="pending").count()
    except Exception:
        pending_orders_count = 0
    return {"site": site, "pending_orders_count": pending_orders_count}

app.register_blueprint(front_bp, url_prefix='/')

csrf.exempt(api_bp)
app.register_blueprint(api_bp, url_prefix='/api')

app.register_blueprint(admin_bp, url_prefix='/admin')


@app.errorhandler(404)
def page_not_found(e):
    return render_template('error/404error.html'), 404

@app.errorhandler(429)
def ratelimit_handler(e):
    user_id = session.get("user_id")
    username = session.get("username")

    desc_detail = getattr(e, "description", str(e))
    if user_id:
        user_info = f"User ID: {user_id} ({username})" if username else f"User ID: {user_id}"
        log_desc = f"{user_info} - {desc_detail}"
    else:
        log_desc = desc_detail

    try:
        err_log = ErrorLog(
            user_id=str(user_id) if user_id else None,
            username=str(username) if username else None,
            ip_address=request.remote_addr,
            endpoint=request.path,
            method=request.method,
            status_code=429,
            error_type="Rate Limit Exceeded",
            description=log_desc,
            user_agent=request.headers.get("User-Agent", "")[:500]
        )
        db.session.add(err_log)
        db.session.commit()
    except Exception as db_err:
        db.session.rollback()
        print(f"[ErrorLog Save Failed] {db_err}")


    alert_details = {
        "User ID": user_id if user_id else "Guest (Unauthenticated)",
        "Username": username if username else "N/A",
        "IP Address": request.remote_addr,
        "Path": request.path,
        "Method": request.method,
        "Details": desc_detail,
    }

    send_security_alert("Rate Limit Exceeded (HTTP 429)", alert_details)

    return render_template('error/429error.html'), 429


@app.errorhandler(500)
def internal_server_error(e):
    user_id = session.get("user_id")
    username = session.get("username")
    try:
        err_log = ErrorLog(
            user_id=str(user_id) if user_id else None,
            username=str(username) if username else None,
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
            "User ID": user_id if user_id else "Guest (Unauthenticated)",
            "Username": username if username else "N/A",
            "IP Address": request.remote_addr,
            "Path": request.path,
            "Method": request.method,
            "Error": str(e),
        }
    )
    return render_template('error/500error.html'), 500



if __name__ == '__main__':
    app.run(debug=True)
