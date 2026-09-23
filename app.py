from flask import Flask, render_template, request
from config import Config
from extensions import db, migrate, limiter
from front import front_bp
from api import api_bp
from admin import admin_bp
from security_notify import send_security_alert
from extensions import csrf


app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)
migrate.init_app(app, db)

limiter.init_app(app)
csrf.init_app(app)

# load model
import models

app.register_blueprint(front_bp, url_prefix='/')

app.register_blueprint(api_bp, url_prefix='/api')

app.register_blueprint(admin_bp, url_prefix='/admin')


@app.errorhandler(404)
def page_not_found(e):
    return render_template('error/404error.html'), 404

@app.errorhandler(429)
def ratelimit_handler(e):
    send_security_alert(
        "Rate Limit Exceeded (HTTP 429)",
        {
            "IP Address": request.remote_addr,
            "Path": request.path,
            "Method": request.method,
            "Details": getattr(e, "description", str(e)),
        }
    )
    return render_template('error/429error.html'), 429

@app.errorhandler(500)
def internal_server_error(e):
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
