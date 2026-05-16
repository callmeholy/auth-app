from flask import Blueprint, request, jsonify, g
from ..models import db, User, Session
from ..middleware import token_required

users_bp = Blueprint("users", __name__)


@users_bp.route("/me", methods=["GET"])
@token_required
def get_profile():
    return jsonify({"user": g.current_user.to_dict()}), 200


@users_bp.route("/me", methods=["PUT"])
@token_required
def update_profile():
    data = request.get_json()
    if not data:
        return jsonify({"error": "Тело запроса пустое."}), 400
    user = g.current_user
    if "first_name" in data:
        if not data["first_name"].strip():
            return jsonify({"error": "Имя не может быть пустым."}), 400
        user.first_name = data["first_name"].strip()
    if "last_name" in data:
        if not data["last_name"].strip():
            return jsonify({"error": "Фамилия не может быть пустой."}), 400
        user.last_name = data["last_name"].strip()
    if "middle_name" in data:
        user.middle_name = data["middle_name"].strip() if data["middle_name"] else None
    if "email" in data:
        new_email = data["email"].lower().strip()
        existing = User.query.filter_by(email=new_email).first()
        if existing and existing.id != user.id:
            return jsonify({"error": "Этот email уже используется."}), 409
        user.email = new_email
    db.session.commit()
    return jsonify({
        "message": "Профиль обновлён.",
        "user": user.to_dict()
    }), 200


@users_bp.route("/me", methods=["DELETE"])
@token_required
def delete_account():
    user = g.current_user
    user.is_active = False
    Session.query.filter_by(user_id=user.id, is_active=True).update({"is_active": False})
    db.session.commit()
    return jsonify({
        "message": "Аккаунт деактивирован. Все сессии завершены."
    }), 200
