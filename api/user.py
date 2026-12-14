from api import api_bp
from flask import jsonify
from flask_jwt_extended import jwt_required, get_jwt
from models import User


@api_bp.route('/user')
@jwt_required()
def users():
    claims = get_jwt()
    if (claims.get("role") or "").lower() != "admin":
        return jsonify({"error": "Admin privileges required."}), 403

    rows = [
        {
            "user_id": u.user_id,
            "username": u.username,
            "email": u.email,
            "role": u.role,
            "profile_pic": u.profile_pic,
        }
        for u in User.query.order_by(User.user_id.asc()).all()
    ]
    return jsonify(rows), 200
