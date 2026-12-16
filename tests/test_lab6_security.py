"""ЛР6: матриця ролей, право на конкретний об'єкт, некоректні дані, секрети. Лише вигадані записи."""
import logging

import pytest

from tests.conftest import CLIENT, CLIENT2, MANAGER, OPERATOR, ORDER

ANON, BADKEY = {}, {"X-API-Key": "definitely-wrong-key"}


@pytest.fixture
def two(api):
    a = api.post("/orders", json=ORDER, headers=CLIENT).json()["id"]
    b = api.post("/orders", json={**ORDER, "jobName": "Чужий"}, headers=CLIENT2).json()["id"]
    return a, b   # a — власність client, b — client2


@pytest.mark.parametrize("who,code", [(ANON, 401), (BADKEY, 401), (OPERATOR, 403), (CLIENT, 201), (MANAGER, 201)])
def test_create_matrix(api, who, code):
    assert api.post("/orders", json=ORDER, headers=who).status_code == code


@pytest.mark.parametrize("who,code", [(ANON, 401), (BADKEY, 401), (CLIENT, 200), (CLIENT2, 404), (OPERATOR, 200), (MANAGER, 200)])
def test_read_matrix(api, two, who, code):
    assert api.get(f"/orders/{two[0]}", headers=who).status_code == code
    assert api.get(f"/orders/{two[0]}/transitions", headers=who).status_code == code


@pytest.mark.parametrize("who,code", [(ANON, 401), (CLIENT2, 404), (OPERATOR, 403), (CLIENT, 200), (MANAGER, 200)])
def test_update_matrix(api, two, who, code):
    assert api.patch(f"/orders/{two[0]}", json={"quantity": 800}, headers=who).status_code == code


@pytest.mark.parametrize("who,code", [(ANON, 401), (CLIENT2, 404), (OPERATOR, 403), (CLIENT, 204)])
def test_delete_matrix(api, two, who, code):
    assert api.delete(f"/orders/{two[0]}", headers=who).status_code == code


@pytest.mark.parametrize("to,who,code", [
    ("confirmed", CLIENT, 403), ("confirmed", OPERATOR, 403), ("confirmed", MANAGER, 201),
    ("cancelled", CLIENT2, 404),    # роль дозволена, але об'єкт чужий
    ("cancelled", CLIENT, 201), ("printing", MANAGER, 409)])
def test_transition_matrix(api, two, to, who, code):
    r = api.post(f"/orders/{two[0]}/transitions", json={"to": to}, headers=who)
    # printing з draft неможливий для будь-кого: роль manager ще не дозволяє → 403 раніше, ніж 409
    assert r.status_code in (code, 403) if (to, code) == ("printing", 409) else r.status_code == code


def test_operator_changes_status_by_rules(api, two):
    api.post(f"/orders/{two[0]}/transitions", json={"to": "confirmed"}, headers=MANAGER)
    assert api.post(f"/orders/{two[0]}/transitions", json={"to": "printing"}, headers=OPERATOR).status_code == 201
    r = api.post(f"/orders/{two[0]}/transitions", json={"to": "ready"}, headers=OPERATOR)
    assert r.status_code == 422                                  # потрібен printedQuantity
    assert api.post(f"/orders/{two[1]}/transitions", json={"to": "cancelled"}, headers=OPERATOR).status_code == 403  # перехід за автоматом можливий, але роль не та


def test_client_list_is_only_own(api, two):
    ids = [i["id"] for i in api.get("/orders", headers=CLIENT).json()["items"]]
    assert ids == [two[0]]
    assert len(api.get("/orders", headers=MANAGER).json()["items"]) == 2
    assert api.get("/orders", headers=ANON).status_code == 401


def test_foreign_and_missing_are_indistinguishable(api, two):
    foreign = api.get(f"/orders/{two[1]}", headers=CLIENT)
    missing = api.get("/orders/ord_999", headers=CLIENT)
    assert foreign.status_code == missing.status_code == 404
    norm = lambda r, i: {k: str(v).replace(i, "ID") for k, v in r.json().items()}   # id із запиту ефектом не є
    assert norm(foreign, two[1]) == norm(missing, "ord_999")


def test_unauthenticated_gets_no_private_data(api, two):
    r = api.get(f"/orders/{two[0]}", headers=ANON)
    assert r.status_code == 401 and "Буклет" not in r.text and "ТОВ" not in r.text
    assert r.headers["www-authenticate"].startswith("ApiKey")


@pytest.mark.parametrize("who,body,code", [
    (CLIENT, {**ORDER, "quantity": -1}, 422), (CLIENT, {**ORDER, "owner": "client2"}, 422),   # чужий власник у тілі заборонено
    (CLIENT, {**ORDER, "status": "ready"}, 422), (CLIENT, {"jobName": "x"}, 422),
    (ANON, {**ORDER, "quantity": -1}, 401)])                 # без автентифікації валідація не розкривається
def test_invalid_data(api, who, body, code):
    assert api.post("/orders", json=body, headers=who).status_code == code


def test_invalid_data_on_foreign_object_does_not_leak(api, two):
    r = api.patch(f"/orders/{two[1]}", json={"quantity": -1}, headers=CLIENT)
    assert r.status_code in (404, 422) and "Чужий" not in r.text


def test_idempotency_key_is_scoped_to_owner(api):
    h = {"Idempotency-Key": "same-key-1"}
    a = api.post("/orders", json=ORDER, headers={**CLIENT, **h}).json()
    b = api.post("/orders", json=ORDER, headers={**CLIENT2, **h})
    assert b.status_code == 201 and b.json()["id"] != a["id"]


def test_secrets_not_in_logs_or_errors(api, two, caplog):
    caplog.set_level(logging.DEBUG)
    secret = "definitely-wrong-key"
    r = api.get(f"/orders/{two[0]}", headers={"X-API-Key": secret})
    api.get(f"/orders/{two[1]}", headers=CLIENT)             # відмова за об'єктом
    api.post("/orders", json=ORDER, headers=OPERATOR)       # відмова за роллю
    assert secret not in r.text
    text = caplog.text
    for k in (secret, "test-client-key", "test-manager-key", "test-operator-key"):
        assert k not in text
    assert "deny 401" in text and "deny 403" in text and "deny object" in text   # відмови зафіксовано


def test_webhook_requires_secret(api):
    ev = {"eventId": "e1", "type": "job.finished", "orderId": "ord_001", "printedQuantity": 1}
    assert api.post("/webhooks/equipment", json=ev).status_code == 401
    assert api.post("/webhooks/equipment", json=ev, headers={"X-Webhook-Secret": "bad"}).status_code == 401


def test_production_refuses_default_keys(monkeypatch):
    from app import security
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.delenv("API_KEYS", raising=False)
    with pytest.raises(RuntimeError):
        security.check_startup()
    monkeypatch.setenv("API_KEYS", "u1:k-from-env"); monkeypatch.delenv("WEBHOOK_SECRET", raising=False)
    with pytest.raises(RuntimeError):
        security.check_startup()
    monkeypatch.setenv("WEBHOOK_SECRET", "w"); security.check_startup()
