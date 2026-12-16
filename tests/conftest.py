import pytest
from fastapi.testclient import TestClient

MANAGER = {"X-API-Key": "test-manager-key"}
OPERATOR = {"X-API-Key": "test-operator-key"}
CLIENT = {"X-API-Key": "test-client-key"}
CLIENT2 = {"X-API-Key": "test-client2-key"}

ORDER = {"jobName": "Буклет", "customer": "ТОВ Вигадана", "format": "A5",
         "paperGradeId": "coated-130", "quantity": 500}


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    from app.main import app
    with TestClient(app) as c:
        yield c


@pytest.fixture
def order(api):
    r = api.post("/orders", json=ORDER, headers=CLIENT)
    assert r.status_code == 201
    return r.json()
