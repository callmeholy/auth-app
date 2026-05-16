from flask import Blueprint, request, jsonify, g
from ..models import db, User, Role, AccessRule, BusinessElement
from ..middleware import token_required, admin_required

admin_bp = Blueprint('admin', __name__)


@admin_bp.route('/users', methods=['GET'])
@token_required
@admin_required
def get_all_users():
    users = User.query.all()
    return jsonify({'users': [u.to_dict() for u in users],
                    'total': len(users)}), 200


@admin_bp.route('/users/<int:user_id>/role', methods=['PUT'])
@token_required
@admin_required
def change_user_role(user_id):
    data = request.get_json()
    if not data or not data.get('role'):
        return jsonify({"error": "Необходимо указать поле 'role'."}), 400

    user = User.query.get(user_id)
    if not user:
        return jsonify({"error": "Пользователь не найден."}), 404

    role = Role.query.filter_by(name=data["role"]).first()
    if not role:
        return jsonify({"error": f"Роль '{data['role']}' не существует."}), 404

    if user.id == g.current_user.id and role.name != 'admin':
        return jsonify({"error": "Нельзя снять роль администратора с себя."}), 400
    user.role = role
    db.session.commit()

    return jsonify({
        "message": f"Роль изменена на '{role.name}'.",
        "user": user.to_dict()
    }), 200

@admin_bp.route('/roles', methods=['GET'])
@token_required
@admin_required
def get_roles():
    roles = Role.query.all()
    return jsonify({
        "roles": [{"id": r.id, "name": r.name} for r in roles]
    }), 200


@admin_bp.route("/elements", methods=["GET"])
@token_required
@admin_required
def get_elements():
    elements = BusinessElement.query.all()
    return jsonify({
        "elements": [
            {"id": e.id, "name": e.name, "description": e.description}
            for e in elements
        ]
    }), 200


@admin_bp.route("/rules", methods=["GET"])
@token_required
@admin_required
def get_rules():
    role_filter = request.args.get("role")
    query = AccessRule.query
    if role_filter:
        role = Role.query.filter_by(name=role_filter).first()
        if not role:
            return jsonify({"error": f"Роль '{role_filter}' не найдена."}), 404
        query = query.filter_by(role_id=role.id)

    rules = query.all()
    return jsonify({
        "rules": [r.to_dict() for r in rules],
        "total": len(rules)
    }), 200


@admin_bp.route("/rules/<int:rule_id>", methods=["PUT"])
@token_required
@admin_required
def update_rule(rule_id):
    data = request.get_json()
    if not data:
        return jsonify({"error": "Тело запроса пустое."}), 400

    rule = AccessRule.query.get(rule_id)
    if not rule:
        return jsonify({"error": "Правило не найдено."}), 404

    permission_fields = [
        "can_read", "can_read_all", "can_create",
        "can_update", "can_update_all",
        "can_delete", "can_delete_all"
    ]

    for field in permission_fields:
        if field in data:
            if not isinstance(data[field], bool):
                return jsonify({"error": f"Поле '{field}' должно быть true или false."}), 400
            setattr(rule, field, data[field])

    db.session.commit()

    return jsonify({
        "message": "Правило обновлено.",
        "rule": rule.to_dict()
    }), 200
