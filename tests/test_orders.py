"""Позитивні й негативні перевірки контракту (критерії приймання з тем 1–3)."""
import pytest

from tests.conftest import CLIENT, CLIENT2, MANAGER, OPERATOR, ORDER


# ---------- створення ----------

def test_create_returns_201_location_and_draft(api):
    r = api.post("/orders", json=ORDER, headers=CLIENT)
    assert r.status_code == 201
    body = r.json()
    assert r.headers["Location"] == f"/orders/{body['id']}"
    assert body["status"] == "draft" and body["id"].startswith("ord_")
    assert (body["widthMm"], body["heightMm"]) == (148, 210)
    assert body["printedQuantity"] is None


@pytest.mark.parametrize("qty", [0, -1, 1.5, "500"])
def test_invalid_quantity_rejected(api, qty):
    r = api.post("/orders", json={**ORDER, "quantity": qty}, headers=CLIENT)
    assert r.status_code == 422
    assert r.headers["content-type"].startswith("application/problem+json")


def test_quantity_boundary_one_is_ok(api):
    assert api.post("/orders", json={**ORDER, "quantity": 1}, headers=CLIENT).status_code == 201


def test_unknown_field_rejected(api):
    bad = {**ORDER, "qunatity": 5}
    assert api.post("/orders", json=bad, headers=CLIENT).status_code == 422


@pytest.mark.parametrize("paper,code", [("nope", "PAPER_UNKNOWN"), ("coated-300", "PAPER_UNAVAILABLE")])
def test_paper_rules(api, paper, code):
    r = api.post("/orders", json={**ORDER, "paperGradeId": paper}, headers=CLIENT)
    assert r.status_code == 422 and r.json()["code"] == code


def test_malformed_json_is_problem(api):
    r = api.post("/orders", content="{bad", headers={**CLIENT, "Content-Type": "application/json"})
    assert r.status_code == 422


def test_idempotency_key_prevents_duplicate(api):
    h = {**CLIENT, "Idempotency-Key": "try-1"}
    first = api.post("/orders", json=ORDER, headers=h)
    again = api.post("/orders", json=ORDER, headers=h)
    assert first.status_code == 201 and again.status_code == 200
    assert first.json()["id"] == again.json()["id"]
    assert len(api.get("/orders", headers=CLIENT).json()["items"]) == 1


def test_idempotency_key_reused_with_other_body_409(api):
    h = {**CLIENT, "Idempotency-Key": "try-2"}
    first = api.post("/orders", json=ORDER, headers=h).json()
    r = api.post("/orders", json={**ORDER, "quantity": 999}, headers=h)
    assert r.status_code == 409 and r.json()["code"] == "IDEMPOTENCY_KEY_REUSED"
    assert r.json()["orderId"] == first["id"]
    assert len(api.get("/orders", headers=CLIENT).json()["items"]) == 1


# ---------- автентифікація / авторизація ----------

def test_no_key_401(api):
    assert api.get("/orders").status_code == 401


def test_bad_key_401(api):
    assert api.get("/orders", headers={"X-API-Key": "wrong"}).status_code == 401


def test_other_client_cannot_see_order_404(api, order):
    assert api.get(f"/orders/{order['id']}", headers=CLIENT2).status_code == 404
    assert api.get(f"/orders/{order['id']}", headers=MANAGER).status_code == 200


def test_operator_cannot_create(api):
    assert api.post("/orders", json=ORDER, headers=OPERATOR).status_code == 403


# ---------- читання, ETag, кеш ----------

def test_get_etag_and_304(api, order):
    r = api.get(f"/orders/{order['id']}", headers=CLIENT)
    tag = r.headers["ETag"]
    r2 = api.get(f"/orders/{order['id']}", headers={**CLIENT, "If-None-Match": tag})
    assert r2.status_code == 304 and r2.content == b""


def test_missing_order_404(api):
    assert api.get("/orders/ord_999", headers=MANAGER).status_code == 404


def test_method_not_allowed_405(api):
    r = api.put("/orders", headers=MANAGER, json={})
    assert r.status_code == 405
    assert r.headers["allow"] == "GET, POST"
    assert r.headers["content-type"].startswith("application/problem+json")


def test_undecodable_body_is_problem(api):
    r = api.post("/orders", content=b"\xff\xfe{", headers={**CLIENT, "Content-Type": "application/json"})
    assert r.status_code in (400, 422)
    assert r.headers["content-type"].startswith("application/problem+json")


# ---------- PATCH ----------

def test_patch_changes_only_given_field(api, order):
    r = api.patch(f"/orders/{order['id']}", json={"jobName": "Новий"}, headers=CLIENT)
    assert r.status_code == 200
    assert r.json()["jobName"] == "Новий" and r.json()["quantity"] == 500


def test_patch_null_clears_note(api):
    o = api.post("/orders", json={**ORDER, "note": "текст"}, headers=CLIENT).json()
    r = api.patch(f"/orders/{o['id']}", json={"note": None}, headers=CLIENT)
    assert r.json()["note"] is None


def test_patch_with_stale_etag_412(api, order):
    url = f"/orders/{order['id']}"
    tag = api.get(url, headers=CLIENT).headers["ETag"]
    assert api.patch(url, json={"quantity": 700}, headers={**CLIENT, "If-Match": tag}).status_code == 200
    stale = api.patch(url, json={"quantity": 900}, headers={**CLIENT, "If-Match": tag})
    assert stale.status_code == 412
    assert api.get(url, headers=CLIENT).json()["quantity"] == 700


# ---------- скінченний автомат ----------

def _go(api, oid, to, who, **extra):
    return api.post(f"/orders/{oid}/transitions", json={"to": to, **extra}, headers=who)


def test_full_lifecycle(api, order):
    oid = order["id"]
    assert _go(api, oid, "confirmed", MANAGER).status_code == 201
    assert _go(api, oid, "printing", OPERATOR).status_code == 201
    r = _go(api, oid, "ready", OPERATOR, printedQuantity=503)
    assert r.status_code == 201
    assert r.json()["quantity"] == 500 and r.json()["printedQuantity"] == 503
    hist = api.get(f"/orders/{oid}/transitions", headers=CLIENT).json()
    assert [h["toStatus"] for h in hist] == ["draft", "confirmed", "printing", "ready"]


def test_cannot_patch_quantity_while_printing(api, order):
    oid = order["id"]
    _go(api, oid, "confirmed", MANAGER); _go(api, oid, "printing", OPERATOR)
    r = api.patch(f"/orders/{oid}", json={"quantity": 700}, headers=MANAGER)
    assert r.status_code == 409 and r.json()["code"] == "STATE_CONFLICT"
    assert api.get(f"/orders/{oid}", headers=MANAGER).json()["quantity"] == 500


def test_illegal_transition_409_and_no_history(api, order):
    r = _go(api, order["id"], "ready", MANAGER, printedQuantity=1)
    assert r.status_code == 409 and "confirmed" in r.json()["allowed"]
    assert len(api.get(f"/orders/{order['id']}/transitions", headers=CLIENT).json()) == 1


def test_client_cannot_confirm_403(api, order):
    assert _go(api, order["id"], "confirmed", CLIENT).status_code == 403


def test_ready_requires_printed_quantity(api, order):
    oid = order["id"]
    _go(api, oid, "confirmed", MANAGER); _go(api, oid, "printing", OPERATOR)
    assert _go(api, oid, "ready", OPERATOR).status_code == 422


def test_delete_only_draft(api, order):
    oid = order["id"]
    _go(api, oid, "confirmed", MANAGER)
    assert api.delete(f"/orders/{oid}", headers=CLIENT).status_code == 409
    o2 = api.post("/orders", json=ORDER, headers=CLIENT).json()
    assert api.delete(f"/orders/{o2['id']}", headers=CLIENT).status_code == 204
    assert api.delete(f"/orders/{o2['id']}", headers=CLIENT).status_code == 404  # ідемпотентно за ефектом


# ---------- список ----------

def test_cursor_pagination_no_duplicates(api):
    ids = [api.post("/orders", json=ORDER, headers=CLIENT).json()["id"] for _ in range(5)]
    page1 = api.get("/orders?limit=2", headers=CLIENT).json()
    api.post("/orders", json=ORDER, headers=CLIENT)  # новий запис між запитами
    seen = [i["id"] for i in page1["items"]]
    cur = page1["nextCursor"]
    while cur:
        p = api.get(f"/orders?limit=2&cursor={cur}", headers=CLIENT).json()
        seen += [i["id"] for i in p["items"]]
        cur = p["nextCursor"]
    assert seen[:5] == ids and len(seen) == len(set(seen)) == 6


def test_filter_status_or(api, order):
    _go(api, order["id"], "confirmed", MANAGER)
    api.post("/orders", json=ORDER, headers=CLIENT)
    r = api.get("/orders?status=confirmed&status=printing", headers=MANAGER).json()
    assert [i["status"] for i in r["items"]] == ["confirmed"]
    assert api.get("/orders?status=bogus", headers=MANAGER).status_code == 422


def test_limit_bounds(api):
    assert api.get("/orders?limit=0", headers=MANAGER).status_code == 422
    assert api.get("/orders?limit=101", headers=MANAGER).status_code == 422


# ---------- webhook ----------

def test_webhook_duplicate_event_processed_once(api, order):
    oid = order["id"]
    _go(api, oid, "confirmed", MANAGER); _go(api, oid, "printing", OPERATOR)
    ev = {"eventId": "evt_1", "type": "job.finished", "orderId": oid, "printedQuantity": 500}
    h = {"X-Webhook-Secret": "test-webhook-secret"}
    assert api.post("/webhooks/equipment", json=ev, headers=h).json()["duplicate"] is False
    assert api.post("/webhooks/equipment", json=ev, headers=h).json()["duplicate"] is True
    hist = api.get(f"/orders/{oid}/transitions", headers=MANAGER).json()
    assert [h["toStatus"] for h in hist].count("ready") == 1


def test_webhook_bad_secret_401(api):
    assert api.post("/webhooks/equipment", json={"eventId": "x"}, headers={"X-Webhook-Secret": "no"}).status_code == 401
