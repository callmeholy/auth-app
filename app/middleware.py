from functools import wraps
from datetime import datetime, timezone
from flask import request, jsonify, g
import jwt
from .models import db, User, Session, AccessRule, BusinessElement
from config import Config


def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get("Authorization")
        if not auth_header:
            return jsonify({"error": "Токен отсутствует. Необходима авторизация."}), 401
        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            return jsonify({"error": "Неверный формат. Используйте: Bearer <token>"}), 401
        token = parts[1]

        try:
            payload = jwt.decode(token, Config.SECRET_KEY, algorithms=["HS256"])
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Токен истёк. Войдите заново."}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": "Недействительный токен."}), 401

        session = Session.query.filter_by(token=token, is_active=True).first()
        if not session:
            return jsonify({"error": "Сессия недействительна. Войдите заново."}), 401

        user = User.query.get(payload.get("user_id"))
        if not user or not user.is_active:
            return jsonify({"error": "Пользователь не найден или деактивирован."}), 401

        g.current_user = user
        return f(*args, **kwargs)

    return decorated


def check_permission(user, element_name: str, permission: str) -> bool:
    element = BusinessElement.query.filter_by(name=element_name).first()
    if not element:
        return False
    rule = AccessRule.query.filter_by(
        role_id=user.role_id,
        element_id=element.id
    ).first()
    if not rule:
        return False

    return bool(getattr(rule, permission, False))


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if g.current_user.role.name != "admin":
            return jsonify({"error": "Доступ запрещён. Требуется роль администратора."}), 403
        return f(*args, **kwargs)
    return decorated
