"""Автентифікація (хто ти?) за API-ключем і авторизація (що тобі можна?) за роллю.

Лабораторна 6: замініть API-ключі на OAuth 2.0 / JWT (Bearer) — інтерфейс `Principal` лишиться тим самим.
Ключі тут — ЛИШЕ тестові, з .env або значень за замовчуванням.
"""
import os
from dataclasses import dataclass

from fastapi import Header

from .errors import ApiProblem

DEFAULT_KEYS = "manager:test-manager-key,operator:test-operator-key,client:test-client-key,client2:test-client2-key"

ROLES = {"manager": "manager", "operator": "operator", "client": "client", "client2": "client"}

# Матриця доступу: дія -> ролі, яким вона дозволена
ACCESS = {
    "order:create": {"manager", "client"},
    "order:read": {"manager", "operator", "client"},     # client — лише свої (перевірка об'єкта)
    "order:update": {"manager", "client"},                  # лише draft (перевіряє сервіс)
    "order:transition": {"manager", "operator", "client"},  # які саме — schemas.TRANSITION_ROLES
    "order:delete": {"manager", "client"},                  # лише draft
}


@dataclass(frozen=True)
class Principal:
    user: str
    role: str


def _keys() -> dict[str, str]:
    raw = os.getenv("API_KEYS", DEFAULT_KEYS)
    pairs = (p.split(":", 1) for p in raw.split(",") if ":" in p)
    return {key.strip(): user.strip() for user, key in pairs}


def current_principal(x_api_key: str | None = Header(default=None)) -> Principal:
    if not x_api_key:
        raise ApiProblem(401, "Потрібна автентифікація", "Додайте заголовок X-API-Key", "/problems/unauthenticated")
    user = _keys().get(x_api_key)
    if not user:
        raise ApiProblem(401, "Невірний ключ", "", "/problems/unauthenticated")
    return Principal(user=user, role=ROLES.get(user, "client"))


def require(principal: Principal, action: str) -> None:
    if principal.role not in ACCESS[action]:
        raise ApiProblem(403, "Доступ заборонено", f"Роль {principal.role} не може {action}", "/problems/forbidden")


def check_owner(principal: Principal, owner: str) -> None:
    """Перевірка доступу до конкретного об'єкта (OWASP API1: BOLA).
    Повертаємо 404, а не 403, щоб не розкривати факт існування чужого замовлення."""
    if principal.role == "client" and principal.user != owner:
        raise ApiProblem(404, "Не знайдено", "Замовлення не існує", "/problems/not-found")
