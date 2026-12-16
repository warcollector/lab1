"""Симулятор поліграфічного обладнання (ЛР7). Окремий процес, порт 8001.

Запуск:  uvicorn simulator.main:app --port 8001
- POST /jobs          поставити завдання друку (202 + Location)
- GET  /jobs/{id}     стан завдання
- GET  /events        журнал подій для ОПИТУВАННЯ: ?after=<seq>&limit=<n> (стабільний порядок за seq)
- GET  /telemetry     стан машини
- POST /faults        збої: error_rate, delay_s, duplicate_webhooks, webhook_enabled, webhook_retries
Кожна подія: {eventId, seq, type, jobId, orderId, status, printedQuantity, at}.
Webhook: POST на CALLBACK_URL із заголовком X-Webhook-Secret; при невдачі — повтори зі зростаючою паузою.
"""
import asyncio
import os
import random
import uuid
from datetime import datetime, timezone

import httpx
from fastapi import FastAPI, HTTPException, Query, Response
from pydantic import BaseModel, Field

app = FastAPI(title="Press Simulator", version="0.2.0")

CALLBACK_URL = os.getenv("CALLBACK_URL", "http://127.0.0.1:8000/webhooks/equipment")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "test-webhook-secret")

JOBS: dict[str, dict] = {}
EVENTS: list[dict] = []
DELIVERY: list[dict] = []          # журнал спроб доставки webhook (для звіту й діагностики)
STATE = {"sheets_total": 0, "ink_pct": 100.0, "temp_c": 24.0}
FAULTS = {"error_rate": 0.0, "delay_s": 0.0, "duplicate_webhooks": True, "sheets_per_sec": 50,
          "webhook_enabled": True, "webhook_retries": 3, "webhook_retry_base_s": 0.5}


class JobIn(BaseModel):
    orderId: str
    quantity: int = Field(gt=0)


class Faults(BaseModel):
    error_rate: float = Field(0.0, ge=0, le=1)
    delay_s: float = Field(0.0, ge=0, le=30)
    duplicate_webhooks: bool = True
    sheets_per_sec: int = Field(50, ge=1, le=10_000)
    webhook_enabled: bool = True
    webhook_retries: int = Field(3, ge=0, le=10)
    webhook_retry_base_s: float = Field(0.5, ge=0.05, le=10)


def _now():
    return datetime.now(timezone.utc).isoformat()


async def _maybe_fail():
    if FAULTS["delay_s"]:
        await asyncio.sleep(FAULTS["delay_s"])
    if random.random() < FAULTS["error_rate"]:
        raise HTTPException(503, "Обладнання тимчасово недоступне", headers={"Retry-After": "2"})


def _emit(type_: str, job: dict) -> dict:
    ev = {"eventId": f"evt_{uuid.uuid4().hex[:10]}", "seq": len(EVENTS) + 1, "type": type_, "jobId": job["id"],
          "orderId": job["orderId"], "status": job["status"], "printedQuantity": job["printed"], "at": _now()}
    EVENTS.append(ev)
    if FAULTS["webhook_enabled"]:
        asyncio.create_task(_deliver(ev))
    return ev


async def _deliver(ev: dict):
    """Доставка webhook: до 1+webhook_retries спроб; пауза base·2^n. Дублі — свідомо (at-least-once)."""
    copies = 2 if FAULTS["duplicate_webhooks"] and ev["type"] == "job.finished" else 1
    async with httpx.AsyncClient(timeout=3) as client:
        for _ in range(copies):
            for attempt in range(FAULTS["webhook_retries"] + 1):
                try:
                    r = await client.post(CALLBACK_URL, json=ev, headers={"X-Webhook-Secret": WEBHOOK_SECRET})
                    ok = r.status_code < 300
                    DELIVERY.append({"eventId": ev["eventId"], "attempt": attempt + 1, "result": r.status_code})
                except httpx.HTTPError as e:
                    ok = False
                    DELIVERY.append({"eventId": ev["eventId"], "attempt": attempt + 1, "result": type(e).__name__})
                if ok:
                    break
                if attempt < FAULTS["webhook_retries"]:
                    await asyncio.sleep(FAULTS["webhook_retry_base_s"] * 2 ** attempt)
            # після вичерпання спроб подія лишається в /events — споживач забере її опитуванням


async def _run(job_id: str):
    job = JOBS[job_id]
    job["status"] = "printing"
    _emit("job.started", job)
    while job["printed"] < job["quantity"]:
        await asyncio.sleep(1)
        step = min(FAULTS["sheets_per_sec"], job["quantity"] - job["printed"])
        job["printed"] += step
        STATE["sheets_total"] += step
        STATE["ink_pct"] = max(0.0, STATE["ink_pct"] - step * 0.001)
        STATE["temp_c"] = round(24 + random.uniform(0, 8), 1)
    job["status"] = "finished"
    _emit("job.finished", job)


@app.post("/jobs", status_code=202)
async def create_job(body: JobIn, response: Response):
    await _maybe_fail()
    job_id = f"job_{uuid.uuid4().hex[:8]}"
    JOBS[job_id] = {"id": job_id, "orderId": body.orderId, "quantity": body.quantity, "printed": 0,
                    "status": "queued", "createdAt": _now()}
    asyncio.create_task(_run(job_id))
    response.headers["Location"] = f"/jobs/{job_id}"
    return JOBS[job_id]


@app.get("/jobs/{job_id}")
async def get_job(job_id: str):
    await _maybe_fail()
    if job_id not in JOBS:
        raise HTTPException(404, "Завдання не знайдено")
    return JOBS[job_id]


@app.get("/events")
async def events(after: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=500)):
    await _maybe_fail()
    items = [e for e in EVENTS if e["seq"] > after][:limit]
    return {"items": items, "lastSeq": EVENTS[-1]["seq"] if EVENTS else 0}


@app.get("/deliveries")
async def deliveries():
    return {"items": DELIVERY}


@app.get("/telemetry")
async def telemetry():
    await _maybe_fail()
    busy = any(j["status"] == "printing" for j in JOBS.values())
    return {"machineId": "press-01", "state": "printing" if busy else "idle", "measuredAt": _now(),
            "temperatureC": STATE["temp_c"], "inkPercent": round(STATE["ink_pct"], 2),
            "sheetsTotal": STATE["sheets_total"]}


@app.post("/faults")
def set_faults(body: Faults):
    FAULTS.update(body.model_dump())
    return FAULTS


@app.get("/health")
def health():
    return {"status": "ok"}
