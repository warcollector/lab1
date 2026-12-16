"""ЛР4: збереження після перезапуску, пошук/фільтр/пагінація, цілісність, узгодженість статусу й журналу
-> submissions/lab04/ (checks.json, observations.md, schema.sql)"""
import json
import sqlite3
import tempfile
from pathlib import Path

from livelab import ROOT, Log, Server, save

OUT = ROOT / "submissions/lab04"
NAMES = ["Буклет весна", "Буклет літо", "Каталог 100%", "Листівка_А", "Плакат"]
BASE = {"customer": "ТОВ Вигадана Друкарня", "format": "A5", "paperGradeId": "coated-130", "quantity": 300}


def snapshot(L, title):
    r = L.call(title, "GET", "/orders?limit=100", "manager")
    return [(i["id"], i["status"]) for i in r.json()["items"]]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    db = Path(tempfile.mkdtemp()) / "lab04.db"
    srv = Server(db); srv.start()
    checks = {}
    try:
        L = Log(srv)
        # ---- 1. наповнення, потім аварійний перезапуск процесу ----
        for n in NAMES:
            L.call(f"Створення «{n}»", "POST", "/orders", "client", {**BASE, "jobName": n})
        L.call("Підтвердження ord_001", "POST", "/orders/ord_001/transitions", "manager", {"to": "confirmed"})
        L.call("Підтвердження ord_002", "POST", "/orders/ord_002/transitions", "manager", {"to": "confirmed"})
        L.call("Запуск друку ord_002", "POST", "/orders/ord_002/transitions", "operator", {"to": "printing"})
        before = snapshot(L, "ДО перезапуску: список")
        hist_before = L.call("ДО перезапуску: історія ord_002", "GET", "/orders/ord_002/transitions", "manager").json()
        srv.kill(); srv.start()                              # ← процес вбито і запущено заново
        after = snapshot(L, "ПІСЛЯ перезапуску: список")
        hist_after = L.call("ПІСЛЯ перезапуску: історія ord_002", "GET", "/orders/ord_002/transitions", "manager").json()
        checks["restart"] = {"before": before, "after": after, "same_orders": before == after,
                             "same_history": hist_before == hist_after,
                             "history_statuses": [h["toStatus"] for h in hist_after]}

        # ---- 2. пошук, фільтр, пагінація ----
        L.call("Пошук q=буклет (регістр не важливий)", "GET", "/orders?q=%D0%B1%D1%83%D0%BA%D0%BB%D0%B5%D1%82", "manager")
        L.call("Пошук q=% (шукається буквально)", "GET", "/orders?q=%25", "manager")
        L.call("Пошук + фільтр: q=буклет, status=confirmed", "GET",
               "/orders?q=%D0%B1%D1%83%D0%BA%D0%BB%D0%B5%D1%82&status=confirmed", "manager")
        L.call("Фільтр: status=confirmed або printing", "GET", "/orders?status=confirmed&status=printing", "manager")
        pages, cur, seen = [], None, []
        for k in range(1, 5):
            r = L.call(f"Пагінація: сторінка {k} (limit=2)", "GET", "/orders?limit=2" + (f"&cursor={cur}" if cur else ""),
                       "manager").json()
            ids = [i["id"] for i in r["items"]]
            pages.append(ids); seen += ids; cur = r["nextCursor"]
            if k == 1:                                      # новий запис між запитами не ламає сторінки
                L.call("Новий запис між запитами", "POST", "/orders", "client", {**BASE, "jobName": "Новий між сторінками"})
            if not cur:
                break
        checks["pagination"] = {"pages": pages, "no_duplicates": len(seen) == len(set(seen)),
                                "all_old_orders_seen": all(f"ord_00{i}" in seen for i in range(1, 6)),
                                "order_is_stable": seen == sorted(seen)}

        # ---- 3. цілісність на рівні СУБД ----
        raw = sqlite3.connect(db); raw.execute("PRAGMA foreign_keys = ON")
        integrity = []
        for title, sql in [
            ("CHECK: quantity = 0", "INSERT INTO orders (id,job_name,customer,format,paper_grade_id,quantity,owner,"
                                    "created_at,updated_at) VALUES ('x1','a','b','A5','coated-130',0,'u','t','t')"),
            ("FOREIGN KEY: невідомий матеріал", "INSERT INTO orders (id,job_name,customer,format,paper_grade_id,quantity,"
                                                "owner,created_at,updated_at) VALUES ('x2','a','b','A5','nope',1,'u','t','t')"),
            ("FOREIGN KEY: журнал без замовлення", "INSERT INTO transitions (order_id,from_status,to_status,at,actor) "
                                                   "VALUES ('ord_404',NULL,'draft','t','u')"),
            ("UNIQUE: дублікат зовнішнього id", "INSERT INTO orders (id,job_name,customer,format,paper_grade_id,quantity,"
                                                "owner,created_at,updated_at) VALUES ('ord_001','a','b','A5','coated-130',1,"
                                                "'u','t','t')")]:
            try:
                raw.execute(sql); raw.commit(); integrity.append({"title": title, "rejected": False, "error": ""})
            except sqlite3.IntegrityError as e:
                integrity.append({"title": title, "rejected": True, "error": str(e)})
        checks["integrity"] = integrity

        # ---- 4. узгодженість статусу й журналу (імітація збою запису журналу) ----
        o0 = L.call("Стан ord_001 перед збоєм", "GET", "/orders/ord_001", "manager").json()
        raw.execute("CREATE TRIGGER fail_journal BEFORE INSERT ON transitions WHEN NEW.to_status='printing' "
                    "BEGIN SELECT RAISE(ABORT,'journal failure'); END"); raw.commit()
        bad = L.call("Перехід confirmed → printing при збої журналу", "POST", "/orders/ord_001/transitions", "operator",
                     {"to": "printing"})
        o1 = L.call("Стан ord_001 після збою", "GET", "/orders/ord_001", "manager").json()
        h1 = L.call("Журнал ord_001 після збою", "GET", "/orders/ord_001/transitions", "manager").json()
        raw.execute("DROP TRIGGER fail_journal"); raw.commit()
        ok = L.call("Той самий перехід після усунення збою", "POST", "/orders/ord_001/transitions", "operator",
                    {"to": "printing"})
        checks["atomicity"] = {"failed_status": bad.status_code, "status_before": o0["status"], "status_after_fail": o1["status"],
                               "version_before": o0["version"], "version_after_fail": o1["version"],
                               "journal_after_fail": [h["toStatus"] for h in h1], "retry_status": ok.status_code,
                               "leaked_internals": "journal failure" in bad.text or "Traceback" in bad.text}
        schema = [r[0] + ";" for r in raw.execute("SELECT sql FROM sqlite_master WHERE sql IS NOT NULL ORDER BY "
                                                  "CASE type WHEN 'table' THEN 0 ELSE 1 END, name")]
        version = raw.execute("PRAGMA user_version").fetchone()[0]
        raw.close()
        checks["schema_version"] = version
        (OUT / "schema.sql").write_text(f"-- PRAGMA user_version = {version}\n" + "\n\n".join(schema) + "\n", encoding="utf-8")
        save(L.items, OUT, "observations", {"checks": checks})
        print(json.dumps(checks, ensure_ascii=False, indent=1)[:2500])
    finally:
        srv.kill()


if __name__ == "__main__":
    main()
