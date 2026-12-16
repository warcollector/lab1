"""Маршрути HTTP: лише перетворення HTTP <-> виклики сервісу.

Запуск:  uvicorn app.main:app --reload       Документація: http://127.0.0.1:8000/docs
"""
import asyncio
import logging
import os
import re
import time
import uuid
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi.responses import JSONResponse
from fastapi import Depends, FastAPI, Header, Query, Request, Response, status

from . import db, errors, integration, services
from .errors import ApiProblem
from .schemas import (OrderCreate, OrderPage, OrderPatch, OrderRead, OrderStatus, PaperGrade, TransitionCreate,
                      TransitionRead)
from . import security
from .security import Principal, current_principal, require

log = logging.getLogger("print-api")
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO").upper(), format="%(asctime)s %(levelname)s %(name)s %(message)s")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    security.check_startup()
    db.init_db()
    task = None
    interval = float(os.getenv("POLL_INTERVAL", "0"))      # 0 = фонове опитування вимкнено
    if interval > 0:
        async def loop():
            while True:
                try:
                    await asyncio.to_thread(integration.poll_once)
                except Exception as e:                       # тимчасовий збій не зупиняє цикл
                    log.warning("poll failed: %s", type(e).__name__)
                await asyncio.sleep(interval)
        task = asyncio.create_task(loop())
    yield
    if task:
        task.cancel()


app = FastAPI(
    title="Print Orders API",
    version="0.1.0",
    description="Навчальний сервіс поліграфічних замовлень (В 2.2, НУЛП). Усі дані вигадані.",
    lifespan=lifespan,
)
errors.install(app)

Who = Annotated[Principal, Depends(current_principal)]
PROBLEM = {"model": dict, "content": {"application/problem+json": {}}}


STATS = {"started": time.time(), "requests": 0, "by_class": {"2xx": 0, "3xx": 0, "4xx": 0, "5xx": 0}, "total_ms": 0.0}
_RID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


@app.middleware("http")
async def request_id_and_timing(request: Request, call_next):
    """X-Request-Id для діагностики + безпечний журнал: метод, шлях, код, тривалість. Без заголовків, тіл і query."""
    given = request.headers.get("X-Request-Id", "")
    rid = given if _RID.match(given) else uuid.uuid4().hex[:12]     # чужий рядок не потрапляє в журнал (захист від log injection)
    start = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception as exc:                                         # непередбачена помилка: журнал без тіла запиту
        log.error("rid=%s %s %s -> 500 unhandled %s", rid, request.method, request.url.path, type(exc).__name__)
        response = JSONResponse(errors._body(500, "Внутрішня помилка сервера", "Для звернення назвіть X-Request-Id",
                                             "/problems/internal", request.url.path),
                                status_code=500, media_type=errors.PROBLEM)
    ms = (time.perf_counter() - start) * 1000
    response.headers["X-Request-Id"] = rid
    STATS["requests"] += 1; STATS["total_ms"] += ms
    STATS["by_class"][f"{response.status_code // 100}xx"] = STATS["by_class"].get(f"{response.status_code // 100}xx", 0) + 1
    log.info("rid=%s %s %s -> %s %.1fms", rid, request.method, request.url.path, response.status_code, ms)
    return response


@app.get("/health", tags=["service"])
def health():
    """Живість: процес відповідає (без перевірки залежностей)."""
    return {"status": "ok"}


@app.get("/ready", tags=["service"], responses={503: {"description": "Не готовий"}})
def ready():
    """Готовність: база доступна, схема потрібної версії. Саме її перевіряє оркестратор перед трафіком."""
    try:
        version = db.schema_version()
        with db.read() as conn:
            conn.execute("SELECT 1 FROM orders LIMIT 1")
    except Exception as exc:
        log.error("not ready: %s", type(exc).__name__)
        raise ApiProblem(503, "Сервіс не готовий", "", "/problems/not-ready", code="NOT_READY")
    if version < max(db.MIGRATIONS):
        raise ApiProblem(503, "Схема бази застаріла", f"{version} < {max(db.MIGRATIONS)}", "/problems/not-ready", code="NOT_READY")
    return {"status": "ready", "schemaVersion": version}


@app.get("/metrics", tags=["service"])
def metrics(who: Who):
    """Лічильники для контролю працездатності: запити, частка помилок, середня тривалість (лише менеджер)."""
    require(who, "integration:sync")
    n = max(STATS["requests"], 1)
    return {"uptimeSeconds": round(time.time() - STATS["started"]), "requests": STATS["requests"],
            "byClass": STATS["by_class"], "errorRate5xx": round(STATS["by_class"]["5xx"] / n, 4),
            "avgMs": round(STATS["total_ms"] / n, 2)}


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
    if not security.webhook_secret_ok(x_webhook_secret):
        raise ApiProblem(401, "Невірний підпис webhook", "", "/problems/unauthenticated")
    res = integration.ingest(integration.adapt(event), "webhook")
    return {"accepted": True, **res}


@app.post("/integration/poll", tags=["integration"],
          responses={503: {"description": "Обладнання недоступне"}})
def poll_equipment(who: Who):
    """Опитування симулятора (резервний канал і відновлення після збою webhook)."""
    require(who, "integration:sync")
    return integration.poll_once()


@app.get("/integration/events", tags=["integration"])
def equipment_events(who: Who, limit: Annotated[int, Query(ge=1, le=500)] = 100):
    require(who, "integration:sync")
    return {"items": integration.list_events(limit)}
