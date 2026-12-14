from api import api_bp
from flask import request, jsonify
from sqlalchemy import func, or_
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    jwt_required,
    get_jwt_identity,
    get_jwt,
)
from extensions import db, limiter
from models import User, TokenBlocklist
from helper import build_user_jwt_claims


@api_bp.post('/auth/login')
@limiter.limit("10 per minute")
def api_login():
    data = request.get_json(silent=True) or {}
    identifier = (data.get('email') or data.get('username') or '').strip()
    password = data.get('password') or ''

    if not identifier or not password:
        return jsonify({"error": "Email/username and password are required."}), 400

    user = User.query.filter(
        or_(
            func.lower(User.email) == identifier.lower(),
            func.lower(User.username) == identifier.lower(),
        )
    ).first()

    if not user or not check_password_hash(user.password, password):
        return jsonify({"error": "Invalid credentials."}), 401

    claims = build_user_jwt_claims(user)
    identity = str(user.user_id)
    return jsonify({
        "access_token": create_access_token(identity=identity, additional_claims=claims),
        "refresh_token": create_refresh_token(identity=identity, additional_claims=claims),
        "user": {
            "id": user.user_id,
            "username": user.username,
            "email": user.email,
            "role": claims["role"],
        },
    }), 200


@api_bp.post('/auth/register')
@limiter.limit("10 per minute")
def api_register():
    data = request.get_json(silent=True) or {}
    username = (data.get('username') or '').strip()
    email = (data.get('email') or '').strip().lower()
    password = data.get('password') or ''

    if not username or not email or len(password) < 6:
        return jsonify({"error": "Username, email, and password (min 6 chars) are required."}), 400

    if User.query.filter(func.lower(User.email) == email).first():
        return jsonify({"error": "Email already registered."}), 409

    user = User(
        username=username,
        email=email,
        password=generate_password_hash(password),
        role="customer",
        profile_pic=None,
    )
    db.session.add(user)
    db.session.commit()

    claims = build_user_jwt_claims(user)
    identity = str(user.user_id)
    return jsonify({
        "access_token": create_access_token(identity=identity, additional_claims=claims),
        "refresh_token": create_refresh_token(identity=identity, additional_claims=claims),
        "user": {
            "id": user.user_id,
            "username": user.username,
            "email": user.email,
            "role": claims["role"],
        },
    }), 201


@api_bp.post('/auth/refresh')
@jwt_required(refresh=True)
def api_refresh():
    identity = get_jwt_identity()
    user = db.session.get(User, int(identity)) if str(identity).isdigit() else None
    if not user:
        return jsonify({"error": "User no longer exists."}), 401
    claims = build_user_jwt_claims(user)
    return jsonify({
        "access_token": create_access_token(identity=str(user.user_id), additional_claims=claims),
    }), 200


@api_bp.get('/auth/me')
@jwt_required()
def api_me():
    identity = get_jwt_identity()
    claims = get_jwt()
    return jsonify({
        "id": int(identity) if str(identity).isdigit() else identity,
        "username": claims.get("username"),
        "email": claims.get("email"),
        "role": claims.get("role"),
    }), 200


@api_bp.post('/auth/logout')
@jwt_required()
def api_logout():
    claims = get_jwt()
    jti = claims.get("jti")
    identity = get_jwt_identity()
    if jti and not TokenBlocklist.query.filter_by(jti=jti).first():
        db.session.add(
            TokenBlocklist(
                jti=jti,
                token_type=claims.get("type", "access"),
                user_id=int(identity) if identity and str(identity).isdigit() else None,
            )
        )
        db.session.commit()
    return jsonify({"message": "Successfully logged out and token revoked."}), 200
