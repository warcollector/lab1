"""ЛР7: сценарії інтеграції із симулятором: webhook+дублі, опитування, повтор доставки, відновлення після збою
-> submissions/lab07/scenarios.json"""
import json
import tempfile
import time
from pathlib import Path

import httpx

from livelab import ROOT, Server

OUT = ROOT / "submissions/lab07"
API, SIM = 8020, 8021
KEY = {"client": "test-client-key", "manager": "test-manager-key", "operator": "test-operator-key"}
ORDER = {"jobName": "Буклет", "customer": "ТОВ Вигадана Друкарня", "format": "A5", "paperGradeId": "coated-130", "quantity": 100}


def api(method, uri, who, body=None):
    return httpx.request(method, f"http://127.0.0.1:{API}{uri}", json=body, headers={"X-API-Key": KEY[who]}, timeout=10)


def sim(method, uri, body=None):
    return httpx.request(method, f"http://127.0.0.1:{SIM}{uri}", json=body, timeout=5)


def printing_order(name):
    oid = api("POST", "/orders", "client", {**ORDER, "jobName": name}).json()["id"]
    api("POST", f"/orders/{oid}/transitions", "manager", {"to": "confirmed"})
    api("POST", f"/orders/{oid}/transitions", "operator", {"to": "printing"})
    return oid


def start_job(oid):
    return sim("POST", "/jobs", {"orderId": oid, "quantity": 100}).json()["id"]


def status(oid):
    return api("GET", f"/orders/{oid}", "manager").json()["status"]


def history(oid):
    return [h["toStatus"] for h in api("GET", f"/orders/{oid}/transitions", "manager").json()]


def wait_status(oid, want, seconds):
    end = time.time() + seconds
    while time.time() < end:
        if status(oid) == want:
            return True
        time.sleep(0.25)
    return status(oid) == want


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp())
    logs = {"api": OUT / "api.log", "sim": OUT / "simulator.log"}
    for f in logs.values():
        f.write_bytes(b"")
    env = {"SIMULATOR_URL": f"http://127.0.0.1:{SIM}", "CALLBACK_URL": f"http://127.0.0.1:{API}/webhooks/equipment"}
    a = Server(tmp / "l7.db", port=API, logfile=logs["api"], extra_env=env)
    s = Server(tmp / "unused.db", port=SIM, logfile=logs["sim"], extra_env=env, module="simulator.main:app")
    a.start(); s.start()
    res = []
    try:
        # ---------- A. webhook + дублікат ----------
        sim("POST", "/faults", {"duplicate_webhooks": True, "sheets_per_sec": 100, "webhook_enabled": True})
        oid = printing_order("A webhook")
        job = start_job(oid)
        ok = wait_status(oid, "ready", 8)
        time.sleep(0.5)
        ev = [e for e in api("GET", "/integration/events", "manager").json()["items"] if e["orderId"] == oid]
        dl = [d for d in sim("GET", "/deliveries").json()["items"]]
        res.append({"id": "A", "title": "Webhook: подія job.finished надіслана двічі (дублікат)", "order": oid, "job": job,
                    "order_became_ready": ok, "history": history(oid),
                    "ready_entries": history(oid).count("ready"),
                    "recorded_events": [{"type": e["type"], "source": e["source"], "outcome": e["outcome"]} for e in ev],
                    "deliveries_sent": len([d for d in dl if d["eventId"] in {e["eventId"] for e in
                                                                                sim("GET", "/events").json()["items"]
                                                                                if e["orderId"] == oid and e["type"] == "job.finished"}])})
        # ---------- B. опитування без webhook ----------
        sim("POST", "/faults", {"duplicate_webhooks": False, "sheets_per_sec": 100, "webhook_enabled": False})
        oid = printing_order("B poll")
        start_job(oid); time.sleep(2.6)
        before = status(oid)
        p1 = api("POST", "/integration/poll", "manager").json()
        p2 = api("POST", "/integration/poll", "manager").json()
        res.append({"id": "B", "title": "Опитування: webhook вимкнено, стан забираємо через /events", "order": oid,
                    "status_before_poll": before, "status_after_poll": status(oid), "poll_1": p1, "poll_2": p2,
                    "ready_entries": history(oid).count("ready")})
        # ---------- C1. тимчасовий збій приймача — повтор webhook ----------
        sim("POST", "/faults", {"duplicate_webhooks": False, "sheets_per_sec": 100, "webhook_enabled": True,
                                "webhook_retries": 6, "webhook_retry_base_s": 0.5})
        oid = printing_order("C1 retry")
        start_job(oid); time.sleep(0.3)
        a.kill()                                         # сервіс замовлень «впав» під час друку
        time.sleep(3.0)                                  # завдання завершилось, перші спроби доставки невдалі
        a.start()                                        # повернувся в межах вікна повторів
        ok = wait_status(oid, "ready", 12)
        fin = [e for e in sim("GET", "/events").json()["items"] if e["orderId"] == oid and e["type"] == "job.finished"][0]["eventId"]
        att = [{"attempt": d["attempt"], "result": d["result"]} for d in sim("GET", "/deliveries").json()["items"] if d["eventId"] == fin]
        res.append({"id": "C1", "title": "Збій приймача: сервіс замовлень був недоступний, simulator повторює webhook",
                    "order": oid, "order_became_ready": ok, "delivery_attempts": att, "ready_entries": history(oid).count("ready")})
        # ---------- C2. збій довший за вікно повторів — відновлення опитуванням ----------
        sim("POST", "/faults", {"duplicate_webhooks": False, "sheets_per_sec": 100, "webhook_enabled": True,
                                "webhook_retries": 1, "webhook_retry_base_s": 0.2})
        oid = printing_order("C2 poll recovery")
        start_job(oid); time.sleep(0.3)
        a.kill(); time.sleep(8.0)                        # повтори вичерпано, webhook втрачено
        a.start(); time.sleep(0.5)
        still = status(oid)
        p = api("POST", "/integration/poll", "manager").json()
        res.append({"id": "C2", "title": "Webhook втрачено остаточно: відновлення опитуванням після перезапуску",
                    "order": oid, "status_after_restart": still, "poll": p, "status_after_poll": status(oid),
                    "ready_entries": history(oid).count("ready")})
        # ---------- D. симулятор тимчасово недоступний при опитуванні ----------
        sim("POST", "/faults", {"duplicate_webhooks": False, "sheets_per_sec": 100, "webhook_enabled": False})
        oid = printing_order("D simulator outage")
        start_job(oid); time.sleep(2.6)
        sim("POST", "/faults", {"error_rate": 1.0, "webhook_enabled": False})       # /events відповідає 503
        r1 = api("POST", "/integration/poll", "manager")
        sim("POST", "/faults", {"error_rate": 0.0, "webhook_enabled": False})
        r2 = api("POST", "/integration/poll", "manager")
        res.append({"id": "D", "title": "Опитування під час збою обладнання: помилка 503, нічого не втрачено",
                    "order": oid, "poll_during_outage": {"http": r1.status_code, "code": r1.json().get("code")},
                    "poll_after_recovery": {"http": r2.status_code, **r2.json()}, "status_after": status(oid),
                    "ready_entries": history(oid).count("ready")})
        allev = api("GET", "/integration/events", "manager").json()["items"]
        apilog = logs["api"].read_text(encoding="utf-8", errors="replace")
        summary = {"events_recorded": len(allev), "duplicate_log_lines": apilog.count("duplicate event="),
                   "applied": sum(e["outcome"] == "applied" for e in allev),
                   "by_source": {k: sum(e["source"] == k for e in allev) for k in ("webhook", "poll")},
                   "secrets_in_logs": [k for k in ("test-webhook-secret", *KEY.values())
                                       if k in apilog or k in logs["sim"].read_text(encoding="utf-8", errors="replace")]}
        (OUT / "scenarios.json").write_text(json.dumps({"scenarios": res, "summary": summary, "events": allev},
                                                       ensure_ascii=False, indent=2), encoding="utf-8")
        for r in res:
            print(r["id"], r["title"][:60], "| ready:", r.get("ready_entries"))
        print(json.dumps(summary, ensure_ascii=False))
    finally:
        a.kill(); s.kill()


if __name__ == "__main__":
    main()
