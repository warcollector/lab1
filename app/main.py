"""Маршрути HTTP: лише перетворення HTTP <-> виклики сервісу.

Запуск:  uvicorn app.main:app --reload       Документація: http://127.0.0.1:8000/docs
"""
import logging
import time
import uuid
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, Header, Query, Request, Response, status

from . import db, errors, services
from .errors import ApiProblem
from .schemas import (OrderCreate, OrderPage, OrderPatch, OrderRead, OrderStatus, PaperGrade, TransitionCreate,
                      TransitionRead)
from . import security
from .security import Principal, current_principal, require

log = logging.getLogger("print-api")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    security.check_startup()
    db.init_db()
    yield


app = FastAPI(
    title="Print Orders API",
    version="0.1.0",
    description="Навчальний сервіс поліграфічних замовлень (В 2.2, НУЛП). Усі дані вигадані.",
    lifespan=lifespan,
)
errors.install(app)

Who = Annotated[Principal, Depends(current_principal)]
PROBLEM = {"model": dict, "content": {"application/problem+json": {}}}


@app.middleware("http")
async def request_id_and_timing(request: Request, call_next):
    """Ідентифікатор обміну (X-Request-Id) для діагностики + журнал без персональних даних."""
    rid = request.headers.get("X-Request-Id") or uuid.uuid4().hex[:12]
    start = time.perf_counter()
    response = await call_next(request)
    response.headers["X-Request-Id"] = rid
    log.info("rid=%s %s %s -> %s %.1fms", rid, request.method, request.url.path, response.status_code,
             (time.perf_counter() - start) * 1000)
    return response


@app.get("/health", tags=["service"])
def health():
    return {"status": "ok"}


@app.get("/paper-grades", response_model=list[PaperGrade], tags=["catalog"])
def paper_grades():
    return services.list_paper()


@app.post("/orders", status_code=201, response_model=OrderRead, tags=["orders"],
          responses={200: {"description": "Повтор з тим самим Idempotency-Key"}, 401: PROBLEM, 409: PROBLEM,
                     422: PROBLEM})
def create_order(body: OrderCreate, who: Who, response: Response,
                 idempotency_key: Annotated[str | None, Header(max_length=100)] = None):
    require(who, "order:create")
    order, created = services.create_order(body, who, idempotency_key)
    response.status_code = 201 if created else 200
    response.headers["Location"] = f"/orders/{order.id}"
    response.headers["ETag"] = services.etag(order)
    return order


@app.get("/orders", response_model=OrderPage, tags=["orders"])
def list_orders(who: Who,
                status_: Annotated[list[OrderStatus], Query(alias="status")] = [],
                limit: Annotated[int, Query(ge=1, le=100)] = 20,
                cursor: str | None = None,
                q: Annotated[str | None, Query(max_length=100, description="Пошук за jobName або customer")] = None):
    require(who, "order:read")
    items, next_cursor = services.list_orders(who, status_, limit, cursor, q)
    return OrderPage(items=items, nextCursor=next_cursor)


@app.get("/orders/{order_id}", response_model=OrderRead, tags=["orders"],
         responses={304: {"description": "Не змінилося (If-None-Match)"}, 404: PROBLEM})
def get_order(order_id: str, who: Who, response: Response,
              if_none_match: Annotated[str | None, Header()] = None):
    require(who, "order:read")
    order = services.get_order(order_id, who)
    tag = services.etag(order)
    if if_none_match and if_none_match.strip() == tag:
        return Response(status_code=304, headers={"ETag": tag})
    response.headers["ETag"] = tag
    response.headers["Cache-Control"] = "private, no-cache"
    return order


@app.patch("/orders/{order_id}", response_model=OrderRead, tags=["orders"],
           responses={409: PROBLEM, 412: PROBLEM, 422: PROBLEM})
def patch_order(order_id: str, body: OrderPatch, who: Who, response: Response,
                if_match: Annotated[str | None, Header()] = None):
    require(who, "order:update")
    order = services.patch_order(order_id, body, who, if_match)
    response.headers["ETag"] = services.etag(order)
    return order


@app.delete("/orders/{order_id}", status_code=204, tags=["orders"], responses={409: PROBLEM})
def delete_draft(order_id: str, who: Who):
    require(who, "order:delete")
    services.delete_draft(order_id, who)
    return Response(status_code=204)


@app.post("/orders/{order_id}/transitions", response_model=OrderRead, status_code=201, tags=["orders"],
          responses={403: PROBLEM, 409: PROBLEM, 412: PROBLEM})
def add_transition(order_id: str, body: TransitionCreate, who: Who, response: Response,
                   if_match: Annotated[str | None, Header()] = None):
    require(who, "order:transition")
    order = services.add_transition(order_id, body, who, if_match)
    response.headers["ETag"] = services.etag(order)
    return order


@app.get("/orders/{order_id}/transitions", response_model=list[TransitionRead], tags=["orders"])
def order_history(order_id: str, who: Who):
    require(who, "order:read")
    return services.history(order_id, who)


@app.post("/webhooks/equipment", status_code=202, tags=["integration"])
def equipment_webhook(event: dict, x_webhook_secret: Annotated[str | None, Header()] = None):
    """Лабораторна 7: приймає події симулятора. Повтор тієї самої події не змінює стан вдруге."""
    import os
    if not security.webhook_secret_ok(x_webhook_secret):
        raise ApiProblem(401, "Невірний підпис webhook", "", "/problems/unauthenticated")
    if "eventId" not in event:
        raise ApiProblem(422, "Немає eventId", "", "/problems/validation")
    fresh = services.handle_equipment_event(event)
    return {"accepted": True, "duplicate": not fresh}
