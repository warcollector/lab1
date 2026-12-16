"""ЛР7: адаптер, дедуплікація за eventId, узгодженість «подію прийнято + статус», опитування, відновлення."""
import sqlite3

import httpx
import pytest

from app import db, integration
from tests.conftest import CLIENT, MANAGER, OPERATOR, ORDER

HOOK = {"X-Webhook-Secret": "test-webhook-secret"}


def printing_order(api):
    oid = api.post("/orders", json=ORDER, headers=CLIENT).json()["id"]
    api.post(f"/orders/{oid}/transitions", json={"to": "confirmed"}, headers=MANAGER)
    api.post(f"/orders/{oid}/transitions", json={"to": "printing"}, headers=OPERATOR)
    return oid


def finished(oid, eid="evt_1", seq=None, printed=500):
    ev = {"eventId": eid, "type": "job.finished", "jobId": "job_1", "orderId": oid, "printedQuantity": printed,
          "at": "2026-12-17T10:00:00Z"}
    return {**ev, "seq": seq} if seq else ev


def readies(api, oid):
    return [h["toStatus"] for h in api.get(f"/orders/{oid}/transitions", headers=MANAGER).json()].count("ready")


def fake_sim(events, down=None):
    def handler(req):
        if down and down["on"]:
            raise httpx.ConnectError("simulator down")
        after = int(req.url.params.get("after", 0))
        return httpx.Response(200, json={"items": [e for e in events if e["seq"] > after], "lastSeq": len(events)})
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_duplicate_delivery_creates_one_history_entry(api):
    oid = printing_order(api)
    for _ in range(3):
        api.post("/webhooks/equipment", json=finished(oid), headers=HOOK)
    assert readies(api, oid) == 1
    ev = api.get("/integration/events", headers=MANAGER).json()["items"]
    assert len(ev) == 1 and ev[0]["outcome"] == "applied"


def test_adapter_rejects_invalid_event(api):
    for bad in ({}, {"eventId": ""}, {"eventId": "e", "type": "job.finished", "printedQuantity": -5}):
        assert api.post("/webhooks/equipment", json=bad, headers=HOOK).status_code == 422


def test_unknown_event_type_is_recorded_not_applied(api):
    oid = printing_order(api)
    r = api.post("/webhooks/equipment", json={"eventId": "e9", "type": "machine.cooling", "orderId": oid}, headers=HOOK)
    assert r.status_code == 202 and r.json()["outcome"] == "recorded"
    assert api.get(f"/orders/{oid}", headers=MANAGER).json()["status"] == "printing"


def test_event_for_wrong_state_or_unknown_order_does_not_change_state(api):
    oid = api.post("/orders", json=ORDER, headers=CLIENT).json()["id"]          # ще draft
    r = api.post("/webhooks/equipment", json=finished(oid, "e1"), headers=HOOK).json()
    assert r["outcome"].startswith("ignored") and api.get(f"/orders/{oid}", headers=MANAGER).json()["status"] == "draft"
    assert api.post("/webhooks/equipment", json=finished("ord_999", "e2"), headers=HOOK).json()["outcome"].startswith("ignored")


def test_failure_mid_processing_rolls_back_event_and_redelivery_applies(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    path = tmp_path / "atom.db"; monkeypatch.setenv("DB_PATH", str(path))
    from app.main import app
    with TestClient(app, raise_server_exceptions=False) as api:
        oid = printing_order(api)
        raw = sqlite3.connect(path)
        raw.execute("CREATE TRIGGER boom BEFORE INSERT ON transitions WHEN NEW.to_status='ready' "
                    "BEGIN SELECT RAISE(ABORT,'disk error'); END"); raw.commit()
        assert api.post("/webhooks/equipment", json=finished(oid), headers=HOOK).status_code == 500
        assert api.get(f"/orders/{oid}", headers=MANAGER).json()["status"] == "printing"       # статус не змінився
        assert api.get("/integration/events", headers=MANAGER).json()["items"] == []          # подію НЕ зафіксовано
        raw.execute("DROP TRIGGER boom"); raw.commit(); raw.close()                            # збій минув
        r = api.post("/webhooks/equipment", json=finished(oid), headers=HOOK)                   # повторна доставка
        assert r.json()["outcome"] == "applied" and readies(api, oid) == 1


def test_poll_cursor_and_idempotent_second_pass(api):
    oid = printing_order(api)
    events = [{**finished(oid, "p1", 1)}]
    s1 = integration.poll_once("http://sim", fake_sim(events))
    assert (s1["fetched"], s1["applied"], s1["cursorAfter"]) == (1, 1, 1)
    s2 = integration.poll_once("http://sim", fake_sim(events))
    assert s2["fetched"] == 0 and readies(api, oid) == 1


def test_webhook_then_poll_of_same_event_is_duplicate(api):
    oid = printing_order(api)
    api.post("/webhooks/equipment", json=finished(oid, "same", 1), headers=HOOK)
    s = integration.poll_once("http://sim", fake_sim([finished(oid, "same", 1)]))
    assert s["duplicates"] == 1 and s["applied"] == 0 and readies(api, oid) == 1


def test_recovery_after_temporary_outage_loses_nothing(api):
    oid = printing_order(api)
    down = {"on": True}
    events = [finished(oid, "r1", 1)]
    with pytest.raises(Exception) as e:
        integration.poll_once("http://sim", fake_sim(events, down))
    assert getattr(e.value, "status", None) == 503
    assert api.get(f"/orders/{oid}", headers=MANAGER).json()["status"] == "printing"          # подія ще не прийнята
    down["on"] = False                                                                         # обладнання повернулось
    s = integration.poll_once("http://sim", fake_sim(events, down))
    assert s["applied"] == 1 and s["cursorBefore"] == 0 and s["cursorAfter"] == 1


def test_poll_endpoint_needs_manager_and_reports_503(api, monkeypatch):
    assert api.post("/integration/poll", headers=OPERATOR).status_code == 403
    assert api.post("/integration/poll").status_code == 401
    monkeypatch.setenv("SIMULATOR_URL", "http://127.0.0.1:9")
    r = api.post("/integration/poll", headers=MANAGER)
    assert r.status_code == 503 and r.json()["code"] == "SIMULATOR_UNAVAILABLE"


def test_webhook_secret_still_required(api):
    assert api.post("/webhooks/equipment", json=finished("ord_001")).status_code == 401
