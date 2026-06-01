# Backend: Система Аутентификации и Авторизации

Django REST Framework бэкенд с кастомной JWT-аутентификацией и системой управления доступом на основе ролей (RBAC), реализованной с нуля — без использования встроенных механизмов разрешений Django.

---

## Технологии

- **Django 4.2** + **Django REST Framework 3.15**
- **PostgreSQL** (через psycopg2-binary)
- **PyJWT 2.8** — токены кодируются и декодируются напрямую, без simplejwt
- **python-decouple** — конфигурация через `.env`

---

## Система разграничения прав доступа (RBAC)

### Концепция

Доступ управляется через **ролевую модель (RBAC)** с тремя уровнями:

```
Пользователь → [имеет] → Роли → [имеют] → Разрешения (Ресурс + Действие)
```

Разрешение определяет: какая **роль** может выполнять какое **действие** над каким **ресурсом**.

### Схема базы данных

| Таблица | Назначение |
|---|---|
| `users` | Кастомная модель пользователя (вход по email, UUID в качестве PK) |
| `token_blacklist` | Хранит отозванные JWT-идентификаторы (`jti`) для поддержки выхода из системы |
| `roles` | Роли: `admin`, `manager`, `viewer` |
| `user_roles` | Связь многие-ко-многим: пользователь ↔ роль |
| `resources` | Защищённые ресурсы: `products`, `orders`, `reports` |
| `actions` | Допустимые действия: `list`, `create`, `update`, `delete` |
| `role_permissions` | Разрешение: тройка (роль, ресурс, действие) |

### ER-диаграмма (упрощённо)

```
users ──< user_roles >── roles ──< role_permissions >── resources
                                                    \─── actions
users ──< token_blacklist
```

### Матрица разрешений (тестовые данные)

| Роль | products | orders | reports |
|---|---|---|---|
| admin | list, create, update, delete | list, create, update, delete | list, create, update, delete |
| manager | list, create, update | list, create, update | list |
| viewer | list | list | list |

### Как это работает во время запроса

1. Клиент передаёт заголовок `Authorization: Bearer <access_token>`.
2. `JWTAuthentication` (наследник DRF `BaseAuthentication`) декодирует токен, проверяет чёрный список, убеждается, что `user.is_active=True`, и проверяет поле `user.invalidate_before` (для мягко удалённых пользователей).
3. Если токен недействителен → **401 Unauthorized**.
4. `HasResourcePermission` (наследник DRF `BasePermission`) делает запрос в `role_permissions` по ролям пользователя. Если разрешения нет → **403 Forbidden**.
5. Если обе проверки пройдены — представление выполняется и возвращает **200**.

### Поле `invalidate_before`

Поле `DateTimeField` в модели пользователя. Устанавливается в `now()` при:
- **Мягком удалении** — мгновенно инвалидирует все существующие токены пользователя без их хранения в чёрном списке по одному.

Обычный выход из системы (logout) добавляет только `jti` текущего токена в `token_blacklist`.

---

## API-эндпоинты

### Аутентификация — `/api/auth/`

| Метод | URL | Авторизация | Описание |
|---|---|---|---|
| `POST` | `/api/auth/login/` | публичный | Вход: возвращает `{access, refresh}` |
| `POST` | `/api/auth/logout/` | Bearer | Добавить текущий токен в чёрный список |
| `POST` | `/api/auth/refresh/` | публичный | Получить новый access-токен по refresh-токену |

### Пользователи — `/api/users/`

| Метод | URL | Авторизация | Описание |
|---|---|---|---|
| `POST` | `/api/users/register/` | публичный | Регистрация нового пользователя |
| `GET` | `/api/users/me/` | Bearer | Просмотр своего профиля |
| `PUT/PATCH` | `/api/users/me/` | Bearer | Обновление профиля |
| `DELETE` | `/api/users/me/` | Bearer | Мягкое удаление (is_active=False, выход) |

### Администрирование — `/api/admin/` (требуется роль `admin`)

| Метод | URL | Описание |
|---|---|---|
| `GET/POST` | `/api/admin/roles/` | Список или создание ролей |
| `GET/PUT/DELETE` | `/api/admin/roles/{id}/` | Управление конкретной ролью |
| `GET/POST` | `/api/admin/permissions/` | Список или выдача разрешений |
| `DELETE` | `/api/admin/permissions/{id}/` | Отзыв разрешения |
| `GET/POST` | `/api/admin/resources/` | Список или создание ресурсов |
| `GET/POST` | `/api/admin/actions/` | Список или создание действий |
| `GET` | `/api/admin/users/` | Список пользователей с ролями |
| `POST` | `/api/admin/users/{id}/roles/` | Назначить роль пользователю |
| `DELETE` | `/api/admin/users/{id}/roles/{role_id}/` | Снять роль с пользователя |

### Бизнес-объекты (mock) — `/api/business/`

| Метод | URL | Требуемое разрешение |
|---|---|---|
| `GET` | `/api/business/products/` | `products:list` |
| `POST` | `/api/business/products/` | `products:create` |
| `GET` | `/api/business/orders/` | `orders:list` |
| `POST` | `/api/business/orders/` | `orders:create` |
| `GET` | `/api/business/reports/` | `reports:list` |

---

## Структура проекта

```
config/             Настройки Django (settings, urls, wsgi)
core/
  authentication.py   EmailAuthBackend + JWTAuthentication
  permissions.py      HasResourcePermission (RBAC), IsAdminRoleUser
  exceptions.py       Кастомный обработчик ошибок (401/403)
apps/
  users/              Модель пользователя, регистрация, профиль, мягкое удаление
  authapp/            Модель TokenBlacklist, JWT-движок, login/logout/refresh
  access/             RBAC-модели, admin API, команда seed_db
  business/           Mock-представления (products, orders, reports)
```

---

## Установка и запуск

```bash
# 1. Создать виртуальное окружение
python3 -m venv venv && source venv/bin/activate

# 2. Установить зависимости
pip install -r requirements.txt

# 3. Настроить переменные окружения (при необходимости отредактировать .env)
# Укажите DB_USER, DB_PASSWORD и т.д.

# 4. Создать базу данных PostgreSQL
psql -U postgres -c "CREATE DATABASE auth_db;"

# 5. Применить миграции
python manage.py migrate

# 6. Заполнить БД тестовыми данными
python manage.py seed_db

# 7. Запустить сервер
python manage.py runserver
```

---

## Тестовые пользователи (после seed_db)

| Email | Пароль | Роль |
|---|---|---|
| admin@example.com | Admin1234! | admin |
| manager@example.com | Manager1234! | manager |
| viewer@example.com | Viewer1234! | viewer |

---

## Примеры запросов

```bash
# Регистрация
curl -X POST http://localhost:8000/api/users/register/ \
  -H "Content-Type: application/json" \
  -d '{"email":"new@example.com","first_name":"Иван","last_name":"Петров","password":"Pass1234!","confirm_password":"Pass1234!"}'

# Вход
curl -X POST http://localhost:8000/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"email":"viewer@example.com","password":"Viewer1234!"}'
# → {"access": "...", "refresh": "..."}

# Доступный ресурс (viewer имеет products:list) → 200
curl http://localhost:8000/api/business/products/ \
  -H "Authorization: Bearer <access_token>"

# Запрещённый ресурс (viewer не имеет orders:create) → 403
curl -X POST http://localhost:8000/api/business/orders/ \
  -H "Authorization: Bearer <access_token>" \
  -d '{}'

# Без токена → 401
curl http://localhost:8000/api/business/products/

# Выход (токен добавляется в чёрный список)
curl -X POST http://localhost:8000/api/auth/logout/ \
  -H "Authorization: Bearer <access_token>"

# Обновление access-токена
curl -X POST http://localhost:8000/api/auth/refresh/ \
  -H "Content-Type: application/json" \
  -d '{"refresh": "<refresh_token>"}'

# Администратор: список всех ролей
curl http://localhost:8000/api/admin/roles/ \
  -H "Authorization: Bearer <admin_access_token>"

# Администратор: выдать разрешение
curl -X POST http://localhost:8000/api/admin/permissions/ \
  -H "Authorization: Bearer <admin_access_token>" \
  -H "Content-Type: application/json" \
  -d '{"role": "<role_id>", "resource": "<resource_id>", "action": "<action_id>"}'
```
