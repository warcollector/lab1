"""ЛР3: CRUD + 4 обов'язкові перевірки. ЛР4: збереження, історія, пошук, пагінація, узгодженість, цілісність."""
import sqlite3

import pytest
from fastapi.testclient import TestClient

from tests.conftest import CLIENT, MANAGER, OPERATOR, ORDER


# ================= ЛР3 =================

def test_lab3_crud_cycle(api):
    created = api.post("/orders", json=ORDER, headers=CLIENT)
    assert created.status_code == 201
    oid = created.json()["id"]
    assert api.get(f"/orders/{oid}", headers=CLIENT).status_code == 200
    assert api.patch(f"/orders/{oid}", json={"jobName": "Інша назва"}, headers=CLIENT).json()["jobName"] == "Інша назва"
    assert api.delete(f"/orders/{oid}", headers=CLIENT).status_code == 204
    assert api.get(f"/orders/{oid}", headers=CLIENT).status_code == 404


def test_lab3_invalid_value_no_side_effects(api):
    assert api.post("/orders", json={**ORDER, "quantity": -5}, headers=CLIENT).status_code == 422
    assert api.get("/orders", headers=CLIENT).json()["items"] == []


def test_lab3_unknown_order_everywhere(api):
    for call in (lambda: api.get("/orders/ord_999", headers=MANAGER),
                 lambda: api.patch("/orders/ord_999", json={"quantity": 1}, headers=MANAGER),
                 lambda: api.delete("/orders/ord_999", headers=MANAGER),
                 lambda: api.post("/orders/ord_999/transitions", json={"to": "confirmed"}, headers=MANAGER)):
        assert call().status_code == 404


def test_lab3_unhandled_error_is_safe_500(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "t.db"))
    from app import services
    from app.main import app
    monkeypatch.setattr(services, "list_paper", lambda: (_ for _ in ()).throw(RuntimeError("secret-path C:\\db")))
    with TestClient(app, raise_server_exceptions=False) as c:
        r = c.get("/paper-grades")
    assert r.status_code == 500
    assert r.headers["content-type"].startswith("application/problem+json")
    assert "secret" not in r.text and "RuntimeError" not in r.text and "Traceback" not in r.text


# ================= ЛР4 =================

def test_lab4_data_survives_restart(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "persist.db"))
    from app.main import app
    with TestClient(app) as c:                        # перший «запуск»
        oid = c.post("/orders", json=ORDER, headers=CLIENT).json()["id"]
        c.post(f"/orders/{oid}/transitions", json={"to": "confirmed"}, headers=MANAGER)
    with TestClient(app) as c:                        # «перезапуск» процесу
        o = c.get(f"/orders/{oid}", headers=MANAGER).json()
        hist = c.get(f"/orders/{oid}/transitions", headers=MANAGER).json()
    assert o["status"] == "confirmed" and o["version"] == 2
    assert [h["toStatus"] for h in hist] == ["draft", "confirmed"]


def test_lab4_migrations_idempotent_and_versioned(api):
    from app import db
    assert db.schema_version() == max(db.MIGRATIONS)
    db.init_db(); db.init_db()                        # повторна ініціалізація нічого не ламає
    assert db.schema_version() == max(db.MIGRATIONS)
    with db.read() as conn:
        assert conn.execute("SELECT COUNT(*) FROM paper_grades").fetchone()[0] == 3


def test_lab4_status_and_journal_are_atomic(tmp_path, monkeypatch):
    path = tmp_path / "atomic.db"
    monkeypatch.setenv("DB_PATH", str(path))
    from app.main import app
    with TestClient(app, raise_server_exceptions=False) as c:
        oid = c.post("/orders", json=ORDER, headers=CLIENT).json()["id"]
        c.post(f"/orders/{oid}/transitions", json={"to": "confirmed"}, headers=MANAGER)
        raw = sqlite3.connect(path)                   # імітуємо збій запису журналу
        raw.execute("CREATE TRIGGER fail_journal BEFORE INSERT ON transitions WHEN NEW.to_status='printing' "
                    "BEGIN SELECT RAISE(ABORT,'journal failure'); END")
        raw.commit(); raw.close()
        r = c.post(f"/orders/{oid}/transitions", json={"to": "printing"}, headers=OPERATOR)
        assert r.status_code == 500
        o = c.get(f"/orders/{oid}", headers=MANAGER).json()
        hist = c.get(f"/orders/{oid}/transitions", headers=MANAGER).json()
    assert o["status"] == "confirmed" and o["version"] == 2          # статус НЕ змінився
    assert [h["toStatus"] for h in hist] == ["draft", "confirmed"]   # у журналі нічого зайвого


@pytest.mark.parametrize("sql,args,fragment", [
    ("INSERT INTO orders (id,job_name,customer,format,paper_grade_id,quantity,owner,created_at,updated_at)"
     " VALUES ('x','a','b','A5','coated-130',0,'u','t','t')", (), "CHECK"),
    ("INSERT INTO orders (id,job_name,customer,format,paper_grade_id,quantity,owner,created_at,updated_at)"
     " VALUES ('x','a','b','A5','no-such-paper',1,'u','t','t')", (), "FOREIGN KEY"),
    ("INSERT INTO transitions (order_id,from_status,to_status,at,actor) VALUES ('ord_404',NULL,'draft','t','u')",
     (), "FOREIGN KEY"),
])
def test_lab4_integrity_constraints(api, sql, args, fragment):
    from app import db
    with db.read() as conn, pytest.raises(sqlite3.IntegrityError) as e:
        conn.execute(sql, args)
    assert fragment in str(e.value)


def test_lab4_unique_external_id(api, order):
    from app import db
    with db.read() as conn, pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
        conn.execute("INSERT INTO orders (id,job_name,customer,format,paper_grade_id,quantity,owner,created_at,"
                     "updated_at) VALUES (?,'a','b','A5','coated-130',1,'u','t','t')", (order["id"],))


def test_lab4_search_filter_and_pagination(api):
    names = ["Буклет весна", "Буклет літо", "Каталог 100%", "Листівка_А", "Плакат"]
    ids = [api.post("/orders", json={**ORDER, "jobName": n}, headers=CLIENT).json()["id"] for n in names]
    api.post(f"/orders/{ids[0]}/transitions", json={"to": "confirmed"}, headers=MANAGER)

    def titles(qs):
        return [i["jobName"] for i in api.get("/orders" + qs, headers=MANAGER).json()["items"]]

    assert titles("?q=буклет") == ["Буклет весна", "Буклет літо"]          # регістр не важливий (кирилиця теж)
    assert titles("?q=100%25") == ["Каталог 100%"]                          # % шукається буквально
    assert titles("?q=%25") == ["Каталог 100%"]
    assert titles("?q=_") == ["Листівка_А"]                                 # _ не є «будь-який символ»
    assert titles("?q=Буклет&status=confirmed") == ["Буклет весна"]         # пошук + фільтр разом
    assert titles("?q=немає") == []                                         # порожній результат = 200

    seen, cur = [], None
    while True:
        p = api.get("/orders?limit=2" + (f"&cursor={cur}" if cur else ""), headers=MANAGER).json()
        seen += [i["id"] for i in p["items"]]
        cur = p["nextCursor"]
        if not cur:
            break
    assert seen == ids                                                      # повний обхід, стабільний порядок


def test_lab4_bad_cursor_400(api):
    r = api.get("/orders?cursor=not-a-cursor", headers=MANAGER)
    assert r.status_code == 400 and r.json()["code"] == "INVALID_CURSOR"
