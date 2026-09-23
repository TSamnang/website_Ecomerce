import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()


class Config:
    # SQLALCHEMY_DATABASE_URI = "sqlite:///mydb.sqlite3"
    # pip install pymysql

    SQLALCHEMY_DATABASE_URI = os.getenv("SQLALCHEMY_DATABASE_URI", "sqlite:///mydb.sqlite3")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = os.getenv("SECRET_KEY", "change-this")
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=1440)  # session TTL

