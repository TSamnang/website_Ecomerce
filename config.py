import os
import hashlib
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()


def _resolve_jwt_secret(secret_key):
    raw = (os.getenv("JWT_SECRET_KEY") or "").strip()
    if len(raw) >= 32:
        return raw
    base = raw or secret_key or "change-this"
    return hashlib.sha256(f"jwt::{base}".encode("utf-8")).hexdigest()


class Config:
    # SQLALCHEMY_DATABASE_URI = "sqlite:///mydb.sqlite3"
    # pip install pymysql

    SQLALCHEMY_DATABASE_URI = os.getenv("SQLALCHEMY_DATABASE_URI", "sqlite:///mydb.sqlite3")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = os.getenv("SECRET_KEY", "change-this")
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=1440)  # session TTL

    # JWT Security Configuration
    JWT_SECRET_KEY = _resolve_jwt_secret(SECRET_KEY)
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=2)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=7)
    JWT_TOKEN_LOCATION = ["headers", "cookies"]
    JWT_COOKIE_SECURE = os.getenv("JWT_COOKIE_SECURE", "false").lower() == "true"
    JWT_COOKIE_HTTPONLY = True
    JWT_COOKIE_SAMESITE = "Lax"
    JWT_COOKIE_CSRF_PROTECT = False

    # Bakong KHQR Payment Gateway
    BAKONG_TOKEN = os.getenv("BAKONG_TOKEN", "")
    BAKONG_BASE_URL = os.getenv("BAKONG_BASE_URL", "")
    BAKONG_ACCOUNT_ID = os.getenv("BAKONG_ACCOUNT_ID", "")
    BAKONG_MERCHANT_NAME = os.getenv("BAKONG_MERCHANT_NAME", "")
    BAKONG_MERCHANT_CITY = os.getenv("BAKONG_MERCHANT_CITY", "Phnom Penh")
    BAKONG_CURRENCY = os.getenv("BAKONG_CURRENCY", "USD")
    BAKONG_PHONE_NUMBER = os.getenv("BAKONG_PHONE_NUMBER", "")

