from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy
import bcrypt

db = SQLAlchemy()


def utcnow():
    return datetime.now(timezone.utc)


class Role(db.Model):
    __tablename__ = "roles"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)

    users = db.relationship("User", backref="role", lazy=True)
    access_rules = db.relationship("AccessRule", backref="role", lazy=True)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    middle_name = db.Column(db.String(100), nullable=True)  # отчество
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utcnow())
    role_id = db.Column(db.Integer, db.ForeignKey("roles.id"), nullable=False)

    sessions = db.relationship("Session", backref="user", lazy=True)

    def set_password(self, password: str):
        password_bytes = password.encode("utf-8")
        salt = bcrypt.gensalt()
        self.password_hash = bcrypt.hashpw(password_bytes, salt).decode("utf-8")

    def check_password(self, password: str):
        password_bytes = password.encode("utf-8")
        hash_bytes = self.password_hash.encode("utf-8")
        return bcrypt.checkpw(password_bytes, hash_bytes)

    def to_dict(self):
        return {
            "id": self.id,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "middle_name": self.middle_name,
            "email": self.email,
            "role": self.role.name,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat(),
        }


class BusinessElement(db.Model):
    __tablename__ = "business_elements"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.String(255), nullable=True)

    access_rules = db.relationship("AccessRule", backref="element", lazy=True)


class AccessRule(db.Model):
    __tablename__ = "access_rules"

    id = db.Column(db.Integer, primary_key=True)
    role_id = db.Column(db.Integer, db.ForeignKey("roles.id"), nullable=False)
    element_id = db.Column(db.Integer, db.ForeignKey("business_elements.id"), nullable=False)

    can_read = db.Column(db.Boolean, default=False)
    can_read_all = db.Column(db.Boolean, default=False)
    can_create = db.Column(db.Boolean, default=False)
    can_update = db.Column(db.Boolean, default=False)
    can_update_all = db.Column(db.Boolean, default=False)
    can_delete = db.Column(db.Boolean, default=False)
    can_delete_all = db.Column(db.Boolean, default=False)

    def to_dict(self):
        return {
            "id": self.id,
            "role": self.role.name,
            "element": self.element.name,
            "can_read": self.can_read,
            "can_read_all": self.can_read_all,
            "can_create": self.can_create,
            "can_update": self.can_update,
            "can_update_all": self.can_update_all,
            "can_delete": self.can_delete,
            "can_delete_all": self.can_delete_all,
        }


class Session(db.Model):
    __tablename__ = "sessions"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    token = db.Column(db.Text, unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow())
    expires_at = db.Column(db.DateTime, nullable=False)
    is_active = db.Column(db.Boolean, default=True)


def init_db():
    db.create_all()

    if Role.query.first():
        return

    print("Инициализация БД...")

    admin_role = Role(name="admin")
    manager_role = Role(name="manager")
    user_role = Role(name="user")
    guest_role = Role(name="guest")
    db.session.add_all([admin_role, manager_role, user_role, guest_role])
    db.session.flush()

    elements = [
        BusinessElement(name="products", description="Товары"),
        BusinessElement(name="orders", description="Заказы"),
        BusinessElement(name="shops", description="Магазины"),
        BusinessElement(name="users", description="Пользователи"),
        BusinessElement(name="access_rules", description="Правила доступа"),
    ]
    db.session.add_all(elements)
    db.session.flush()
    elem = {e.name: e for e in elements}

    for e in elements:
        db.session.add(AccessRule(
            role=admin_role, element=e,
            can_read=True, can_read_all=True, can_create=True,
            can_update=True, can_update_all=True, can_delete=True, can_delete_all=True
        ))

    db.session.add_all([
        AccessRule(role=manager_role, element=elem["products"],
                   can_read=True, can_read_all=True, can_create=True,
                   can_update=True, can_update_all=True),
        AccessRule(role=manager_role, element=elem["orders"],
                   can_read=True, can_read_all=True, can_create=True,
                   can_update=True, can_update_all=True),
        AccessRule(role=manager_role, element=elem["shops"],
                   can_read=True, can_read_all=True),
        AccessRule(role=manager_role, element=elem["users"],
                   can_read=True, can_read_all=True),
        AccessRule(role=manager_role, element=elem["access_rules"],
                   can_read=True),
    ])

    db.session.add_all([
        AccessRule(role=user_role, element=elem["products"],
                   can_read=True, can_read_all=True),
        AccessRule(role=user_role, element=elem["orders"],
                   can_read=True, can_create=True, can_update=True, can_delete=True),
        AccessRule(role=user_role, element=elem["shops"],
                   can_read=True, can_read_all=True),
        AccessRule(role=user_role, element=elem["users"],
                   can_read=True, can_update=True, can_delete=True),
        AccessRule(role=user_role, element=elem["access_rules"]),  # нет прав
    ])

    db.session.add_all([
        AccessRule(role=guest_role, element=elem["products"],
                   can_read=True, can_read_all=True),
        AccessRule(role=guest_role, element=elem["shops"],
                   can_read=True, can_read_all=True),
        AccessRule(role=guest_role, element=elem["orders"]),
        AccessRule(role=guest_role, element=elem["users"]),
        AccessRule(role=guest_role, element=elem["access_rules"]),
    ])

    users = [
        ("Иван", "Иванов", "Иванович", "admin@example.com", "admin123", admin_role),
        ("Пётр", "Петров", "Петрович", "manager@example.com", "manager123", manager_role),
        ("Сидор", "Сидоров", "Сидорович", "user@example.com", "user123", user_role),
        ("Гость", "Гостев", None, "guest@example.com", "guest123", guest_role),
    ]
    for first, last, middle, email, password, role in users:
        u = User(first_name=first, last_name=last, middle_name=middle,
                 email=email, role=role)
        u.set_password(password)
        db.session.add(u)

    db.session.commit()
    print("БД готова! Тестовые аккаунты:")
    print("  admin@example.com / admin123")
    print("  manager@example.com / manager123")
    print("  user@example.com / user123")
    print("  guest@example.com / guest123")

