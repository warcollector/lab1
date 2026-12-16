"""ЛР5: стани клієнта, тайм-аути, повтори. Мережа імітується (MockTransport); пауз немає (sleep підмінено)."""
import httpx
import pytest

from client.orders_client import MAX_ATTEMPTS, OrdersClient, State

ORDER = {"id": "ord_001", "jobName": "Буклет", "customer": "ТОВ", "format": "A5", "paperGradeId": "coated-130",
         "quantity": 500, "status": "draft", "owner": "client", "version": 1,
         "createdAt": "2026-12-16T10:00:00Z", "updatedAt": "2026-12-16T10:00:00Z", "printedQuantity": None, "note": None}
PAGE = lambda items: {"items": items, "nextCursor": None}


def client(handler, sleeps=None):
    return OrdersClient("http://api.test", "k", transport=httpx.MockTransport(handler),
                        sleep=(sleeps.append if sleeps is not None else lambda s: None))


def test_data_state():
    summ = {k: ORDER[k] for k in ("id", "jobName", "status", "quantity")} | {"createdAt": ORDER["createdAt"]}
    r = client(lambda req: httpx.Response(200, json=PAGE([summ]))).list_orders()
    assert r.state is State.DATA and r.data[0]["id"] == "ord_001" and r.contract_issues == []


def test_empty_is_not_error():
    r = client(lambda req: httpx.Response(200, json=PAGE([]))).list_orders()
    assert r.state is State.EMPTY and r.data == []


def test_retry_temporary_then_success_with_growing_delay():
    calls, sleeps = [], []
    def h(req):
        calls.append(1)
        return httpx.Response(503) if len(calls) < 3 else httpx.Response(200, json=PAGE([]))
    r = client(h, sleeps).list_orders()
    assert r.state is State.EMPTY and r.attempts == 3 and len(sleeps) == 2 and sleeps[1] > sleeps[0]


def test_retries_are_bounded_when_service_down():
    calls = []
    def h(req):
        calls.append(1); raise httpx.ConnectError("refused")
    r = client(h).list_orders()
    assert r.state is State.ERROR and len(calls) == MAX_ATTEMPTS and "недоступний" in r.message


def test_timeout_on_read_is_retried_then_error():
    def h(req): raise httpx.ReadTimeout("slow")
    r = client(h).list_orders()
    assert r.state is State.ERROR and "час очікування" in r.message


def test_4xx_not_retried_and_problem_shown():
    calls = []
    def h(req):
        calls.append(1)
        return httpx.Response(401, json={"title": "Потрібна автентифікація", "status": 401, "type": "/problems/unauthenticated"},
                              headers={"content-type": "application/problem+json"})
    r = client(h).list_orders()
    assert r.state is State.ERROR and r.status == 401 and len(calls) == 1 and "автентифікація" in r.message


def test_retry_after_header_is_respected():
    n, sleeps = [], []
    def h(req):
        n.append(1)
        return httpx.Response(503, headers={"Retry-After": "2"}) if len(n) == 1 else httpx.Response(200, json=PAGE([]))
    client(h, sleeps).list_orders()
    assert sleeps == [2.0]


def test_create_timeout_gives_unknown_and_never_retries_blindly():
    calls = []
    def h(req):
        calls.append(req.headers["idempotency-key"]); raise httpx.ReadTimeout("slow")
    r = client(h).create_order({"jobName": "x"})
    assert r.state is State.UNKNOWN and len(calls) == 1 and r.idempotency_key == calls[0]


def test_reconcile_uses_same_key_and_finds_existing():
    seen = []
    def h(req):
        seen.append(req.headers["idempotency-key"])
        return httpx.Response(200, json=ORDER, headers={"content-type": "application/json"})
    r = client(h).reconcile_create({"jobName": "x"}, "key-123")
    assert seen == ["key-123"] and r.state is State.DATA and r.status == 200 and "раніше" in r.message


def test_create_validation_error_is_error_not_unknown():
    r = client(lambda req: httpx.Response(422, json={"title": "Невалідні дані запиту", "status": 422, "type": "/problems/validation", "errors": []},
                                          headers={"content-type": "application/problem+json"})).create_order({"quantity": -1})
    assert r.state is State.ERROR and r.status == 422


def test_contract_detects_deviation():
    bad = {"items": [{"id": 5}], "nextCursor": None}
    r = client(lambda req: httpx.Response(200, json=bad)).list_orders()
    assert r.contract_issues, "відповідь, що не відповідає схемі, має бути помічена"


def test_api_key_comes_from_environment(monkeypatch):
    monkeypatch.setenv("API_KEY", "from-env")
    c = OrdersClient("http://api.test", transport=httpx.MockTransport(lambda r: httpx.Response(200, json=PAGE([]))))
    assert c.http.headers["x-api-key"] == "from-env"
