"""Автентифікація (хто ти?) за API-ключем і авторизація (що тобі можна?) за роллю.

Лабораторна 6: ключі з середовища (API_KEYS), порівняння за постійний час, аудит відмов без секретів.
Тестові ключі за замовчуванням працюють лише поза APP_ENV=production.
"""
import hmac
import logging
import os
from dataclasses import dataclass

from fastapi import Header, Request

from .errors import ApiProblem

audit = logging.getLogger("print-api.audit")

DEFAULT_KEYS = "manager:test-manager-key,operator:test-operator-key,client:test-client-key,client2:test-client2-key"

ROLES = {"manager": "manager", "operator": "operator", "client": "client", "client2": "client"}

# Матриця доступу: дія -> ролі, яким вона дозволена
ACCESS = {
    "order:create": {"manager", "client"},
    "order:read": {"manager", "operator", "client"},     # client — лише свої (перевірка об'єкта)
    "order:update": {"manager", "client"},                  # лише draft (перевіряє сервіс)
    "order:transition": {"manager", "operator", "client"},  # які саме — schemas.TRANSITION_ROLES
    "order:delete": {"manager", "client"},                  # лише draft
    "integration:sync": {"manager"},                        # ручне опитування обладнання
}


@dataclass(frozen=True)
class Principal:
    user: str
    role: str


def _keys() -> dict[str, str]:
    """Ключі беруться зі змінної середовища API_KEYS ("користувач:ключ,..."). У Git їх немає.
    Тестові значення за замовчуванням дозволені лише поза production."""
    raw = os.getenv("API_KEYS")
    if raw is None:
        if os.getenv("APP_ENV", "dev") == "production":
            raise RuntimeError("APP_ENV=production: змінна API_KEYS обов'язкова, тестові ключі вимкнено")
        raw = DEFAULT_KEYS
    pairs = (p.split(":", 1) for p in raw.split(",") if ":" in p)
    return {user.strip(): key.strip() for user, key in pairs}


def _webhook_secret() -> str:
    secret = os.getenv("WEBHOOK_SECRET")
    if secret is None:
        if os.getenv("APP_ENV", "dev") == "production":
            raise RuntimeError("APP_ENV=production: змінна WEBHOOK_SECRET обов'язкова")
        secret = "test-webhook-secret"
    return secret


def webhook_secret_ok(candidate: str | None) -> bool:
    return bool(candidate) and hmac.compare_digest(candidate.encode(), _webhook_secret().encode())


def check_startup() -> None:
    _keys(); _webhook_secret()  # у production без секретів сервіс не стартує


def _authenticate(candidate: str) -> str | None:
    """Порівняння ключів за постійний час (без витоку через час відповіді); перебираємо всі, не зупиняючись."""
    found = None
    for user, key in _keys().items():
        if hmac.compare_digest(candidate.encode(), key.encode()):
            found = user
    return found


def current_principal(request: Request, x_api_key: str | None = Header(default=None)) -> Principal:
    if not x_api_key:
        audit.warning("deny 401 no-credentials %s %s", request.method, request.url.path)
        raise ApiProblem(401, "Потрібна автентифікація", "Додайте заголовок X-API-Key", "/problems/unauthenticated")
    user = _authenticate(x_api_key)
    if not user:   # сам ключ у журнал не пишемо
        audit.warning("deny 401 bad-credentials %s %s", request.method, request.url.path)
        raise ApiProblem(401, "Невірні облікові дані", "", "/problems/unauthenticated")
    return Principal(user=user, role=ROLES.get(user, "client"))


def require(principal: Principal, action: str) -> None:
    if principal.role not in ACCESS[action]:
        audit.warning("deny 403 user=%s role=%s action=%s", principal.user, principal.role, action)
        raise ApiProblem(403, "Доступ заборонено", f"Роль {principal.role} не може {action}", "/problems/forbidden")


def check_owner(principal: Principal, owner: str, order_id: str = "") -> None:
    """Перевірка доступу до конкретного об'єкта (OWASP API1: BOLA).
    Повертаємо 404, а не 403, щоб не розкривати факт існування чужого замовлення."""
    if principal.role == "client" and principal.user != owner:
        audit.warning("deny object user=%s (чужий об'єкт, відповідь 404)", principal.user)
        raise ApiProblem(404, "Не знайдено", f"Замовлення {order_id} не існує", "/problems/not-found")
