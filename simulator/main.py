"""Симулятор поліграфічного обладнання (лабораторна 7). Окремий процес на порту 8001.

Запуск:  uvicorn simulator.main:app --port 8001
- POST /jobs           — поставити завдання друку (202 Accepted + Location)
- GET  /jobs/{id}      — стан завдання (опитування)
- GET  /telemetry      — стан машини: температура, рівень фарби, лічильник аркушів
- POST /faults         — увімкнути збої: частка 503, затримка, дублі webhook
Після завершення завдання симулятор надсилає webhook job.finished на CALLBACK_URL
(іноді двічі — щоб перевірити дедуплікацію за eventId).
"""
import asyncio
import os
import random
import uuid
from datetime import datetime, timezone

import httpx
from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, Field

app = FastAPI(title="Press Simulator", version="0.1.0")

CALLBACK_URL = os.getenv("CALLBACK_URL", "http://127.0.0.1:8000/webhooks/equipment")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "test-webhook-secret")

JOBS: dict[str, dict] = {}
STATE = {"sheets_total": 0, "ink_pct": 100.0, "temp_c": 24.0}
FAULTS = {"error_rate": 0.0, "delay_s": 0.0, "duplicate_webhooks": True, "sheets_per_sec": 50}


class JobIn(BaseModel):
    orderId: str
    quantity: int = Field(gt=0)


class Faults(BaseModel):
    error_rate: float = Field(0.0, ge=0, le=1)
    delay_s: float = Field(0.0, ge=0, le=30)
    duplicate_webhooks: bool = True
    sheets_per_sec: int = Field(50, ge=1, le=10_000)


def _now():
    return datetime.now(timezone.utc).isoformat()


async def _maybe_fail():
    if FAULTS["delay_s"]:
        await asyncio.sleep(FAULTS["delay_s"])
    if random.random() < FAULTS["error_rate"]:
        raise HTTPException(503, "Обладнання тимчасово недоступне", headers={"Retry-After": "2"})


async def _run(job_id: str):
    job = JOBS[job_id]
    job["status"] = "printing"
    while job["printed"] < job["quantity"] and job["status"] == "printing":
        await asyncio.sleep(1)
        step = min(FAULTS["sheets_per_sec"], job["quantity"] - job["printed"])
        job["printed"] += step
        STATE["sheets_total"] += step
        STATE["ink_pct"] = max(0.0, STATE["ink_pct"] - step * 0.001)
        STATE["temp_c"] = round(24 + random.uniform(0, 8), 1)
    job["status"] = "finished"
    event = {"eventId": f"evt_{uuid.uuid4().hex[:10]}", "type": "job.finished", "jobId": job_id,
             "orderId": job["orderId"], "printedQuantity": job["printed"], "at": _now()}
    copies = 2 if FAULTS["duplicate_webhooks"] else 1
    async with httpx.AsyncClient(timeout=5) as client:
        for _ in range(copies):
            try:
                await client.post(CALLBACK_URL, json=event, headers={"X-Webhook-Secret": WEBHOOK_SECRET})
            except httpx.HTTPError:
                pass  # сервіс замовлень недоступний; він може дізнатися стан опитуванням GET /jobs/{id}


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
