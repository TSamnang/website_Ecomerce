from api import api_bp
from sqlalchemy import text
from extensions import db

@api_bp.route('/user')
def users():
    sql = text("SELECT * FROM user")
    result = db.session.execute(sql)
    rows = [dict(row._mapping) for row in result]
    return rows