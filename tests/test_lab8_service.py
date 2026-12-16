"""ЛР8: готовність, безпечне журналювання, метрики."""
import logging

from tests.conftest import CLIENT, MANAGER, ORDER


def test_health_and_ready(api):
    assert api.get("/health").json() == {"status": "ok"}
    r = api.get("/ready")
    assert r.status_code == 200 and r.json()["schemaVersion"] >= 3


def test_not_ready_when_database_broken(api, monkeypatch):
    from app import db
    monkeypatch.setattr(db, "schema_version", lambda: (_ for _ in ()).throw(RuntimeError("db gone")))
    r = api.get("/ready")
    assert r.status_code == 503 and r.json()["code"] == "NOT_READY" and "db gone" not in r.text


def test_access_log_has_no_secrets_bodies_or_queries(api, caplog):
    caplog.set_level(logging.DEBUG)
    api.post("/orders", json={**ORDER, "customer": "СЕКРЕТНИЙ-ЗАМОВНИК"}, headers=CLIENT)
    api.get("/orders?q=ПРИВАТНИЙ-ПОШУК", headers=CLIENT)
    text = caplog.text
    for forbidden in ("test-client-key", "СЕКРЕТНИЙ-ЗАМОВНИК", "ПРИВАТНИЙ-ПОШУК", "X-API-Key"):
        assert forbidden not in text
    assert "POST /orders -> 201" in text and "GET /orders -> 200" in text


def test_foreign_request_id_is_not_logged_raw(api, caplog):
    caplog.set_level(logging.INFO)
    evil = "abc\nERROR forged line"
    r = api.get("/health", headers={"X-Request-Id": "ok-id_1"})
    assert r.headers["x-request-id"] == "ok-id_1"
    r2 = api.get("/health", headers={"X-Request-Id": "bad id with spaces"})
    assert r2.headers["x-request-id"] != "bad id with spaces" and len(r2.headers["x-request-id"]) == 12
    assert "forged" not in caplog.text and evil not in caplog.text


def test_unhandled_error_has_request_id_and_log_line(tmp_path, monkeypatch, caplog):
    from fastapi.testclient import TestClient
    monkeypatch.setenv("DB_PATH", str(tmp_path / "e.db"))
    from app import services
    from app.main import app
    monkeypatch.setattr(services, "list_paper", lambda: 1 / 0)
    caplog.set_level(logging.INFO)
    with TestClient(app, raise_server_exceptions=False) as c:
        r = c.get("/paper-grades")
    assert r.status_code == 500 and r.headers["x-request-id"] and "ZeroDivision" not in r.text
    assert "-> 500 unhandled ZeroDivisionError" in caplog.text


def test_metrics_counts_and_requires_manager(api):
    assert api.get("/metrics", headers=CLIENT).status_code == 403
    api.get("/orders/ord_404", headers=MANAGER)
    m = api.get("/metrics", headers=MANAGER).json()
    assert m["requests"] >= 2 and m["byClass"]["4xx"] >= 1 and 0 <= m["errorRate5xx"] <= 1
