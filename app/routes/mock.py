from flask import Blueprint, jsonify, g
from ..middleware import token_required, check_permission

mock_bp = Blueprint("mock", __name__)
MOCK_PRODUCTS = [
    {"id": 1, "name": "Ноутбук Dell XPS", "price": 89999, "shop_id": 1},
    {"id": 2, "name": "Мышь Logitech MX", "price": 4999, "shop_id": 1},
    {"id": 3, "name": "Монитор Samsung 27", "price": 34999, "shop_id": 2},
]
MOCK_ORDERS = [
    {"id": 1, "product_id": 1, "quantity": 2, "status": "processing", "owner_id": 3},
    {"id": 2, "product_id": 3, "quantity": 1, "status": "delivered", "owner_id": 3},
    {"id": 3, "product_id": 2, "quantity": 5, "status": "pending", "owner_id": 2},
]
MOCK_SHOPS = [
    {"id": 1, "name": "TechStore Москва", "city": "Москва", "address": "ул. Арбат, 10"},
    {"id": 2, "name": "TechStore Питер", "city": "Санкт-Петербург", "address": "Невский пр., 50"},
]


@mock_bp.route("/products", methods=["GET"])
@token_required
def get_products():
    if not check_permission(g.current_user, "products", "can_read_all"):
        return jsonify({"error": "Forbidden. Нет доступа к товарам."}), 403
    return jsonify({
        "products": MOCK_PRODUCTS,
        "total": len(MOCK_PRODUCTS)
    }), 200


@mock_bp.route("/products", methods=["POST"])
@token_required
def create_product():
    if not check_permission(g.current_user, "products", "can_create"):
        return jsonify({"error": "Forbidden. Нет права создавать товары."}), 403
    return jsonify({
        "message": "Товар создан (mock).",
        "product": {"id": 4, "name": "Новый товар", "price": 0, "shop_id": 1}
    }), 201


@mock_bp.route("/products/<int:product_id>", methods=["DELETE"])
@token_required
def delete_product(product_id):
    if not check_permission(g.current_user, "products", "can_delete_all"):
        return jsonify({"error": "Forbidden. Нет права удалять товары."}), 403
    product = next((p for p in MOCK_PRODUCTS if p["id"] == product_id), None)
    if not product:
        return jsonify({"error": "Товар не найден."}), 404
    return jsonify({"message": f"Товар №{product_id} удалён (mock)."}), 200


@mock_bp.route("/orders", methods=["GET"])
@token_required
def get_orders():
    user = g.current_user

    if check_permission(user, "orders", "can_read_all"):
        orders = MOCK_ORDERS
    elif check_permission(user, "orders", "can_read"):
        orders = [o for o in MOCK_ORDERS if o["owner_id"] == user.id]
    else:
        return jsonify({"error": "Forbidden. Нет доступа к заказам."}), 403
    return jsonify({
        "orders": orders,
        "total": len(orders)
    }), 200


@mock_bp.route("/orders", methods=["POST"])
@token_required
def create_order():
    if not check_permission(g.current_user, "orders", "can_create"):
        return jsonify({"error": "Forbidden. Нет права создавать заказы."}), 403
    return jsonify({
        "message": "Заказ создан (mock).",
        "order": {
            "id": 4,
            "product_id": 1,
            "quantity": 1,
            "status": "pending",
            "owner_id": g.current_user.id
        }
    }), 201


@mock_bp.route("/shops", methods=["GET"])
@token_required
def get_shops():
    if not check_permission(g.current_user, "shops", "can_read_all"):
        return jsonify({"error": "Forbidden. Нет доступа к магазинам."}), 403
    return jsonify({
        "shops": MOCK_SHOPS,
        "total": len(MOCK_SHOPS)
    }), 200