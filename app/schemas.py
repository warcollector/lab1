"""Контракт даних сервісу поліграфічних замовлень (теми 1–3).

Окремі представлення для введення (OrderCreate, OrderPatch) і читання (OrderRead):
id, status, createdAt, version формує сервер, а не клієнт.
"""
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

STRICT = ConfigDict(extra="forbid")  # невідомі поля у запиті (qunatity) -> 422


class OrderStatus(str, Enum):
    draft = "draft"            # чернетка, можна редагувати
    confirmed = "confirmed"    # підтверджено менеджером, видно виробництву
    printing = "printing"      # друкується
    ready = "ready"            # тираж виготовлено
    cancelled = "cancelled"    # скасовано (історія зберігається)


# Скінченний автомат: стан -> дозволені наступні стани
TRANSITIONS: dict[OrderStatus, set[OrderStatus]] = {
    OrderStatus.draft: {OrderStatus.confirmed, OrderStatus.cancelled},
    OrderStatus.confirmed: {OrderStatus.printing, OrderStatus.cancelled},
    OrderStatus.printing: {OrderStatus.ready},
    OrderStatus.ready: set(),
    OrderStatus.cancelled: set(),
}

# Хто ініціює перехід (матриця доступу для переходів)
TRANSITION_ROLES: dict[OrderStatus, set[str]] = {
    OrderStatus.confirmed: {"manager"},
    OrderStatus.printing: {"operator"},
    OrderStatus.ready: {"operator"},
    OrderStatus.cancelled: {"manager", "client"},
}


class Format(str, Enum):
    A3 = "A3"
    A4 = "A4"
    A5 = "A5"


FORMAT_MM = {"A3": (297, 420), "A4": (210, 297), "A5": (148, 210)}


class OrderCreate(BaseModel):
    model_config = STRICT
    jobName: str = Field(min_length=1, max_length=200, examples=["Буклет до конференції"])
    customer: str = Field(min_length=2, max_length=100, examples=["ТОВ Вигадана Друкарня"])
    format: Format = Field(examples=["A5"])
    paperGradeId: str = Field(examples=["coated-130"], description="Ідентифікатор із GET /paper-grades")
    quantity: int = Field(gt=0, le=100_000, strict=True, description="Запланований наклад, примірників",
                          examples=[500])
    note: str | None = Field(default=None, max_length=500)


class OrderPatch(BaseModel):
    """JSON Merge Patch-подібна семантика: відсутнє поле — без змін; note=null — очистити примітку."""
    model_config = STRICT
    jobName: str | None = Field(default=None, min_length=1, max_length=200)
    quantity: int | None = Field(default=None, gt=0, le=100_000, strict=True)
    paperGradeId: str | None = None
    note: str | None = Field(default=None, max_length=500)


class TransitionCreate(BaseModel):
    model_config = STRICT
    to: OrderStatus
    reason: str | None = Field(default=None, max_length=300)
    printedQuantity: int | None = Field(default=None, ge=0, strict=True,
                                        description="Фактичний наклад; обов'язковий для переходу в ready")


class OrderRead(BaseModel):
    id: str = Field(examples=["ord_041"])
    jobName: str
    customer: str
    format: Format
    widthMm: int
    heightMm: int
    paperGradeId: str
    quantity: int = Field(description="Запланований наклад")
    printedQuantity: int | None = Field(description="Фактичний наклад (з'являється після ready)")
    note: str | None
    status: OrderStatus
    owner: str
    createdAt: datetime
    updatedAt: datetime
    version: int
    allowedTransitions: list[OrderStatus] = Field(description="Гіпермедіа-підказка: які переходи можливі зараз")


class OrderSummary(BaseModel):
    """Легке представлення для списку (тема 3, розділ 12)."""
    id: str
    jobName: str
    status: OrderStatus
    quantity: int
    createdAt: datetime


class OrderPage(BaseModel):
    items: list[OrderSummary]
    nextCursor: str | None = Field(description="Непрозорий курсор наступної сторінки або null")


class TransitionRead(BaseModel):
    id: int
    fromStatus: OrderStatus | None
    toStatus: OrderStatus
    at: datetime
    actor: str
    reason: str | None


class PaperGrade(BaseModel):
    id: str
    name: str
    gsm: int = Field(description="Маса, г/м²")
    available: bool
