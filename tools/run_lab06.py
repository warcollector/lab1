"""ЛР6: матриця ролей на справжньому сервері (вигадані записи) -> submissions/lab06/"""
import json
import tempfile
from pathlib import Path

from livelab import ROOT, KEYS, Log, Server, save

OUT = ROOT / "submissions/lab06"
ORDER = {"jobName": "Буклет", "customer": "ТОВ Вигадана Друкарня", "format": "A5", "paperGradeId": "coated-130", "quantity": 500}
ACTORS = ["anon", "badkey", "client", "client2", "operator", "manager"]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp())
    logfile = OUT / "server.log"
    srv = Server(tmp / "l6.db", port=8011, logfile=logfile); srv.start()
    matrix, failures = [], []
    try:
        L = Log(srv)

        def who(a):
            return a if a in KEYS else None

        def run(title, actor, method, uri, expect, body=None, fresh=None):
            hdr = {"X-API-Key": "definitely-wrong-key"} if actor == "badkey" else None
            r = L.call(f"{title} [{actor}]", method, uri, who(actor), body, hdr)
            ok = r.status_code == expect
            matrix.append({"action": title, "actor": actor, "expected": expect, "actual": r.status_code, "ok": ok})
            if not ok:
                failures.append((title, actor, expect, r.status_code))
            return r

        # дві вигадані власності: client -> ord_001, client2 -> ord_002
        L.call("Підготовка: замовлення client", "POST", "/orders", "client", ORDER)
        L.call("Підготовка: замовлення client2", "POST", "/orders", "client2", {**ORDER, "jobName": "Чуже замовлення"})
        for a, c in [("anon", 401), ("badkey", 401), ("client", 201), ("operator", 403), ("manager", 201)]:
            run("Створити замовлення", a, "POST", "/orders", c, ORDER)
        for a, c in [("anon", 401), ("badkey", 401), ("client", 200), ("client2", 404), ("operator", 200), ("manager", 200)]:
            run("Читати ord_001", a, "GET", "/orders/ord_001", c)
        for a, c in [("client", 200), ("client2", 404), ("operator", 200), ("manager", 200)]:
            run("Історія ord_001", a, "GET", "/orders/ord_001/transitions", c)
        for a, c in [("anon", 401), ("client2", 404), ("operator", 403), ("client", 200), ("manager", 200)]:
            run("Змінити ord_001 (draft)", a, "PATCH", "/orders/ord_001", c, {"quantity": 800})
        for a, c in [("client", 403), ("operator", 403), ("manager", 201)]:
            run("Підтвердити ord_001", a, "POST", "/orders/ord_001/transitions", c, {"to": "confirmed"})
        for a, c in [("client", 403), ("operator", 201)]:
            run("Запустити друк ord_001", a, "POST", "/orders/ord_001/transitions", c, {"to": "printing"})
        run("Менеджер може все за автоматом (Скасувати ord_001 після друку → 409 стан)", "manager", "POST", "/orders/ord_001/transitions", 409, {"to": "cancelled"})
        run("Скасувати чуже ord_002 (роль дозволена, об'єкт чужий)", "client", "POST", "/orders/ord_002/transitions", 404, {"to": "cancelled"})
        run("Скасувати своє ord_002", "client2", "POST", "/orders/ord_002/transitions", 201, {"to": "cancelled"})
        for a, c in [("client2", 404), ("operator", 403)]:
            run("Видалити ord_001", a, "DELETE", "/orders/ord_001", c)
        # некоректні дані
        run("Некоректні дані: quantity=-1", "client", "POST", "/orders", 422, {**ORDER, "quantity": -1})
        run("Некоректні дані: чужий власник у тілі", "client", "POST", "/orders", 422, {**ORDER, "owner": "client2"})
        run("Некоректні дані: клієнт задає статус", "client", "POST", "/orders", 422, {**ORDER, "status": "ready"})
        run("Некоректні дані без автентифікації", "anon", "POST", "/orders", 401, {**ORDER, "quantity": -1})
        # список і побічні канали
        lst = L.call("Список для client", "GET", "/orders", "client").json()["items"]
        lst_m = L.call("Список для manager", "GET", "/orders", "manager").json()["items"]
        foreign = L.call("Чуже замовлення (client)", "GET", "/orders/ord_002", "client")
        missing = L.call("Неіснуюче замовлення (client)", "GET", "/orders/ord_999", "client")
        L.call("Webhook без підпису", "POST", "/webhooks/equipment", None, {"eventId": "e1", "type": "job.finished", "orderId": "ord_001"})
        wh = L.items[-1]["status"]
        norm = lambda r, i: {k: str(v).replace(i, "ID") for k, v in r.json().items()}
        log_text = logfile.read_text(encoding="utf-8", errors="replace") if logfile.exists() else ""
        srv.kill()
        log_text = logfile.read_text(encoding="utf-8", errors="replace")
        secrets = list(KEYS.values()) + ["definitely-wrong-key", "test-webhook-secret"]
        checks = {
            "matrix_total": len(matrix), "matrix_failed": failures,
            "client_sees_only_own": all(i["id"] in ("ord_001", "ord_003", "ord_004", "ord_005", "ord_006", "ord_007") for i in lst)
                                    and "ord_002" not in [i["id"] for i in lst],
            "client_list_ids": [i["id"] for i in lst], "manager_list_count": len(lst_m),
            "foreign_equals_missing": foreign.status_code == missing.status_code == 404 and norm(foreign, "ord_002") == norm(missing, "ord_999"),
            "webhook_without_secret": wh,
            "secrets_in_server_log": [k[:4] + "***" for k in secrets if k in log_text],
            "deny_events_logged": {k: log_text.count(k) for k in ("deny 401", "deny 403", "deny object")},
            "www_authenticate": next(o["responseHeaders"].get("www-authenticate") for o in L.items if o["status"] == 401),
        }
        # у журнал запитів (md/json) токени вже замасковані
        save(L.items, OUT, "observations", {"checks": checks, "matrix": matrix})
        print(json.dumps(checks, ensure_ascii=False, indent=1))
    finally:
        srv.kill()


if __name__ == "__main__":
    main()
