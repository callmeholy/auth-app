from datetime import datetime, timedelta, timezone
from flask import Blueprint, request, jsonify
import jwt
from ..models import db, User, Session, Role
from ..middleware import token_required
from config import Config

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json()
    if not data:
        return jsonify({"error": "Тело запроса пустое."}), 400
    required_fields = ["first_name", "last_name", "email", "password", "password_confirm"]
    for field in required_fields:
        if not data.get(field):
            return jsonify({"error": f"Поле '{field}' обязательно."}), 400
    if data["password"] != data["password_confirm"]:
        return jsonify({"error": "Пароли не совпадают."}), 400
    if len(data["password"]) < 6:
        return jsonify({"error": "Пароль должен содержать минимум 6 символов."}), 400
    if User.query.filter_by(email=data["email"].lower()).first():
        return jsonify({"error": "Пользователь с таким email уже существует."}), 409
    default_role = Role.query.filter_by(name="user").first()
    if not default_role:
        return jsonify({"error": "Ошибка конфигурации: роль 'user' не найдена."}), 500

    user = User(
        first_name=data["first_name"],
        last_name=data["last_name"],
        middle_name=data.get("middle_name"),
        email=data["email"].lower(),
        role=default_role,
    )
    user.set_password(data["password"])
    db.session.add(user)
    db.session.commit()
    return jsonify({
        "message": "Регистрация прошла успешно.",
        "user": user.to_dict()
    }), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json()
    if not data or not data.get("email") or not data.get("password"):
        return jsonify({"error": "Необходимо указать email и пароль."}), 400
    user = User.query.filter_by(email=data["email"].lower()).first()
    if not user or not user.check_password(data["password"]):
        return jsonify({"error": "Неверный email или пароль."}), 401
    if not user.is_active:
        return jsonify({"error": "Аккаунт деактивирован."}), 401
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=Config.JWT_EXPIRATION_MINUTES)

    payload = {
        "user_id": user.id,
        "email": user.email,
        "role": user.role.name,
        "exp": expires_at,
        "iat": datetime.now(timezone.utc),
    }
    token = jwt.encode(payload, Config.SECRET_KEY, algorithm="HS256")
    session = Session(
        user_id=user.id,
        token=token,
        expires_at=expires_at,
        is_active=True,
    )
    db.session.add(session)
    db.session.commit()
    return jsonify({
        "message": "Вход выполнен успешно.",
        "token": token,
        "expires_at": expires_at.isoformat(),
        "user": user.to_dict()
    }), 200


@auth_bp.route("/logout", methods=["POST"])
@token_required
def logout():
    token = request.headers.get("Authorization").split()[1]
    session = Session.query.filter_by(token=token, is_active=True).first()
    if session:
        session.is_active = False
        db.session.commit()
    return jsonify({"message": "Выход выполнен успешно."}), 200