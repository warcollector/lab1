"""Інтеграція з обладнанням (ЛР7): адаптер формату, приймання подій (webhook і опитування), дедуплікація, відновлення.

Один шлях для обох каналів: `ingest()`. Запис «подію прийнято» і зміна статусу виконуються в ОДНІЙ транзакції:
  * повторна подія (той самий eventId) -> нічого не змінюється, відповідь «duplicate»;
  * збій посеред обробки -> відкат усього, подію не зафіксовано, тож повторна доставка обробиться заново.
"""
import logging
import os
import sqlite3
from datetime import datetime, timezone

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from . import db, services
from .errors import ApiProblem
from .schemas import OrderStatus, TransitionCreate
from .security import Principal

log = logging.getLogger("print-api.integration")
SYSTEM = Principal(user="equipment", role="operator")
CURSOR_KEY = "simulator_cursor"


class EquipmentEvent(BaseModel):
    """Внутрішня модель події. Формат зовнішньої системи (jobId, at, ...) лишається за межами застосунку."""
    model_config = ConfigDict(extra="ignore")
    event_id: str = Field(min_length=1, max_length=64)
    type: str = Field(min_length=1, max_length=40)
    job_id: str | None = None
    order_id: str | None = None
    printed_quantity: int | None = Field(default=None, ge=0)
    occurred_at: str | None = None
    seq: int | None = None


def adapt(raw: dict) -> EquipmentEvent:
    """Адаптер: формат симулятора -> модель застосунку. Невалідне повідомлення -> 422, стан не змінюється."""
    try:
        return EquipmentEvent(event_id=raw.get("eventId"), type=raw.get("type"), job_id=raw.get("jobId"),
                              order_id=raw.get("orderId"), printed_quantity=raw.get("printedQuantity"),
                              occurred_at=raw.get("at"), seq=raw.get("seq"))
    except (ValidationError, AttributeError) as e:
        raise ApiProblem(422, "Невалідна подія обладнання", str(e.errors()[0]["loc"]) if hasattr(e, "errors") else "",
                         "/problems/validation", code="BAD_EQUIPMENT_EVENT")


def ingest(ev: EquipmentEvent, source: str) -> dict:
    """Прийняти подію. Повертає {"duplicate": bool, "outcome": str}."""
    with db.transaction() as conn:
        try:
            conn.execute("INSERT INTO processed_events (event_id, received_at, source, type, job_id, order_id, outcome)"
                         " VALUES (?,?,?,?,?,?, 'recorded')",
                         (ev.event_id, services.now(), source, ev.type, ev.job_id, ev.order_id))
        except sqlite3.IntegrityError:
            log.info("duplicate event=%s source=%s", ev.event_id, source)
            return {"duplicate": True, "outcome": "duplicate"}
        outcome = "recorded"
        if ev.type == "job.finished" and ev.order_id:
            try:
                services.apply_transition(conn, ev.order_id, TransitionCreate(
                    to=OrderStatus.ready, printedQuantity=ev.printed_quantity or 0, reason=f"job.finished {ev.job_id}"),
                    SYSTEM, None)
                outcome = "applied"
            except ApiProblem as p:   # замовлення не в printing / немає — подію зафіксовано, стан не чіпаємо
                outcome = f"ignored:{p.extra.get('code') or p.status}"
        conn.execute("UPDATE processed_events SET outcome = ? WHERE event_id = ?", (outcome, ev.event_id))
        log.info("event=%s source=%s type=%s order=%s outcome=%s", ev.event_id, source, ev.type, ev.order_id, outcome)
        return {"duplicate": False, "outcome": outcome}


def simulator_url() -> str:
    return os.getenv("SIMULATOR_URL", "http://127.0.0.1:8001")


def _cursor(conn) -> int:
    row = conn.execute("SELECT value FROM sync_state WHERE key = ?", (CURSOR_KEY,)).fetchone()
    return int(row[0]) if row else 0


def poll_once(base_url: str | None = None, client: httpx.Client | None = None) -> dict:
    """Опитування: забрати події після збереженого курсору. Курсор зсувається ПІСЛЯ обробки кожної події;
    збій посередині не втрачає подій, а повторний прохід безпечний завдяки дедуплікації."""
    base = (base_url or simulator_url()).rstrip("/")
    own = client is None
    client = client or httpx.Client(timeout=3)
    try:
        with db.read() as conn:
            cursor = _cursor(conn)
        try:
            r = client.get(f"{base}/events", params={"after": cursor, "limit": 100})
            r.raise_for_status()
        except httpx.HTTPError as e:
            raise ApiProblem(503, "Обладнання недоступне", type(e).__name__, "/problems/dependency",
                             code="SIMULATOR_UNAVAILABLE")
        summary = {"cursorBefore": cursor, "fetched": 0, "applied": 0, "duplicates": 0, "ignored": 0}
        for raw in r.json()["items"]:
            res = ingest(adapt(raw), "poll")
            summary["fetched"] += 1
            summary["duplicates"] += res["duplicate"]
            summary["applied"] += res["outcome"] == "applied"
            summary["ignored"] += res["outcome"].startswith("ignored")
            with db.transaction() as conn:
                conn.execute("INSERT INTO sync_state (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET"
                             " value = excluded.value", (CURSOR_KEY, str(raw["seq"])))
            cursor = raw["seq"]
        summary["cursorAfter"] = cursor
        return summary
    finally:
        if own:
            client.close()


def list_events(limit: int = 100) -> list[dict]:
    with db.read() as conn:
        rows = conn.execute("SELECT event_id, source, type, job_id, order_id, outcome, received_at FROM processed_events"
                            " ORDER BY received_at LIMIT ?", (limit,)).fetchall()
    return [{"eventId": r[0], "source": r[1], "type": r[2], "jobId": r[3], "orderId": r[4], "outcome": r[5],
             "receivedAt": r[6]} for r in rows]
