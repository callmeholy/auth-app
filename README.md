# Система аутентификации и авторизации

Backend-приложение на Flask + SQLite с собственной системой аутентификации
на основе JWT-токенов и ролевой моделью разграничения доступа (RBAC).

---

## Стек технологий

- **Flask** — веб-фреймворк
- **SQLite** — база данных
- **SQLAlchemy** — ORM для работы с БД
- **bcrypt** — хэширование паролей
- **PyJWT** — создание и проверка JWT-токенов

---

## Запуск проекта

```bash
# 1. Установить зависимости
pip install -r requirements.txt

# 2. Запустить сервер
python run.py
```

При первом запуске автоматически создаётся база данных и заполняется тестовыми данными.

### Тестовые аккаунты

| Email | Пароль | Роль |
|---|---|---|
| admin@example.com | admin123 | admin |
| manager@example.com | manager123 | manager |
| user@example.com | user123 | user |
| guest@example.com | guest123 | guest |

---

## Архитектура системы

### Аутентификация

1. Пользователь отправляет `POST /api/auth/login` с email и паролем
2. Сервер проверяет пароль через bcrypt
3. Создаётся JWT-токен содержащий `user_id`, `role`, `exp` (время истечения)
4. Токен сохраняется в таблицу `sessions` в БД
5. При каждом запросе клиент передаёт токен в заголовке: `Authorization: Bearer <token>`
6. Middleware декодирует токен, проверяет сессию в БД, кладёт пользователя в `g.current_user`
7. При logout сессия деактивируется (`is_active=False`) — токен перестаёт работать даже если ещё не истёк

### Авторизация (RBAC)

Используется **Role-Based Access Control** — доступ определяется ролью пользователя.

Система состоит из трёх сущностей:
- **Роли** — admin, manager, user, guest
- **Бизнес-объекты** — к чему применяются права (products, orders, shops, users, access_rules)
- **Правила доступа** — связывают роль + объект + набор разрешений

### Схема БД

```
roles
├── id
└── name (admin / manager / user / guest)

users
├── id
├── first_name, last_name, middle_name
├── email (уникальный)
├── password_hash
├── is_active (False = мягко удалён)
├── created_at
└── role_id → roles.id

business_elements
├── id
├── name (products / orders / shops / users / access_rules)
└── description

access_rules
├── id
├── role_id → roles.id
├── element_id → business_elements.id
├── can_read        (читать свои объекты)
├── can_read_all    (читать все объекты)
├── can_create      (создавать объекты)
├── can_update      (изменять свои объекты)
├── can_update_all  (изменять любые объекты)
├── can_delete      (удалять свои объекты)
└── can_delete_all  (удалять любые объекты)

sessions
├── id
├── user_id → users.id
├── token (JWT-токен)
├── created_at
├── expires_at
└── is_active (False после logout)
```

### Матрица прав

| Объект | Право | admin | manager | user | guest |
|---|---|:---:|:---:|:---:|:---:|
| products | can_read_all | ✅ | ✅ | ✅ | ✅ |
| products | can_create | ✅ | ✅ | ❌ | ❌ |
| products | can_update_all | ✅ | ✅ | ❌ | ❌ |
| products | can_delete_all | ✅ | ❌ | ❌ | ❌ |
| orders | can_read_all | ✅ | ✅ | ❌ | ❌ |
| orders | can_read (свои) | ✅ | ✅ | ✅ | ❌ |
| orders | can_create | ✅ | ✅ | ✅ | ❌ |
| orders | can_update (свои) | ✅ | ✅ | ✅ | ❌ |
| orders | can_delete_all | ✅ | ❌ | ❌ | ❌ |
| shops | can_read_all | ✅ | ✅ | ✅ | ✅ |
| shops | can_create | ✅ | ❌ | ❌ | ❌ |
| users | can_read_all | ✅ | ✅ | ❌ | ❌ |
| users | can_update (свои) | ✅ | ❌ | ✅ | ❌ |
| access_rules | все права | ✅ | ❌ | ❌ | ❌ |

---

## Структура проекта

```
project/
├── app/
│   ├── __init__.py       — фабрика Flask-приложения
│   ├── models.py         — модели БД и инициализация тестовых данных
│   ├── middleware.py     — проверка токена и прав доступа
│   └── routes/
│       ├── auth.py       — регистрация, логин, логаут
│       ├── users.py      — профиль пользователя
│       ├── admin.py      — управление пользователями и правилами
│       └── mock.py       — mock бизнес-объекты
├── config.py             — настройки приложения
├── run.py                — точка входа
└── README.md
```

---

## API эндпоинты

### Аутентификация

| Метод | URL | Описание | Авторизация |
|---|---|---|---|
| POST | /api/auth/register | Регистрация | Нет |
| POST | /api/auth/login | Вход, получение токена | Нет |
| POST | /api/auth/logout | Выход | Bearer токен |

### Профиль пользователя

| Метод | URL | Описание | Авторизация |
|---|---|---|---|
| GET | /api/users/me | Получить профиль | Bearer токен |
| PUT | /api/users/me | Обновить профиль | Bearer токен |
| DELETE | /api/users/me | Удалить аккаунт (мягко) | Bearer токен |

### Администрирование

| Метод | URL | Описание | Роль |
|---|---|---|---|
| GET | /api/admin/users | Список пользователей | admin |
| PUT | /api/admin/users/:id/role | Сменить роль | admin |
| GET | /api/admin/roles | Список ролей | admin |
| GET | /api/admin/elements | Список бизнес-объектов | admin |
| GET | /api/admin/rules | Список правил доступа | admin |
| PUT | /api/admin/rules/:id | Изменить правило | admin |

### Бизнес-объекты (Mock)

| Метод | URL | Описание | Минимальная роль |
|---|---|---|---|
| GET | /api/products | Список товаров | guest |
| POST | /api/products | Создать товар | manager |
| DELETE | /api/products/:id | Удалить товар | admin |
| GET | /api/orders | Список заказов | user (свои) |
| POST | /api/orders | Создать заказ | user |
| GET | /api/shops | Список магазинов | guest |

### Коды ответов

| Код | Описание |
|---|---|
| 200 | Успешно |
| 201 | Создано |
| 400 | Неверные данные запроса |
| 401 | Не авторизован |
| 403 | Forbidden — нет прав |
| 404 | Объект не найден |
| 409 | Конфликт (например email уже занят) |