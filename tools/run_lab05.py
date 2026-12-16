"""ЛР5: штатна й помилкова поведінка клієнта на справжньому API + проксі, що імітує збої -> submissions/lab05/"""
import json
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from client.orders_client import OrdersClient, State  # noqa: E402
from livelab import ROOT, Server  # noqa: E402

OUT = ROOT / "submissions/lab05"
UP, PROXY, DEAD = 8012, 8013, 8019          # справжній API, проксі зі збоями, порт без сервера
ORDER = {"jobName": "Буклет до конференції", "customer": "ТОВ Вигадана Друкарня", "format": "A5",
         "paperGradeId": "coated-130", "quantity": 500}
MODE = {"kind": "pass", "n": 0, "seconds": 0.0}


class Proxy(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def _handle(self):
        body = self.rfile.read(int(self.headers.get("content-length") or 0))
        if MODE["kind"] == "fail503" and MODE["n"] > 0:
            MODE["n"] -= 1
            self.send_response(503); self.send_header("Content-Length", "0"); self.end_headers(); return
        if MODE["kind"] == "delay_before":
            time.sleep(MODE["seconds"])
        h = {k: v for k, v in self.headers.items() if k.lower() in ("x-api-key", "content-type", "idempotency-key", "accept")}
        r = httpx.request(self.command, f"http://127.0.0.1:{UP}{self.path}", content=body, headers=h, timeout=10)
        if MODE["kind"] == "delay_after":           # сервер ВЖЕ виконав запит, але відповідь запізнюється
            time.sleep(MODE["seconds"])
        try:
            self.send_response(r.status_code)
            for k in ("content-type", "location", "etag"):
                if k in r.headers: self.send_header(k, r.headers[k])
            self.send_header("Content-Length", str(len(r.content))); self.end_headers(); self.wfile.write(r.content)
        except OSError:
            pass                                    # клієнт уже відключився за тайм-аутом

    do_GET = do_POST = do_PATCH = do_DELETE = _handle


def admin(method, uri, key, body=None):
    return httpx.request(method, f"http://127.0.0.1:{UP}{uri}", json=body, headers={"X-API-Key": key}, timeout=10)


def mk(port, key="test-client-key", timeout=1.5, log=None):
    return OrdersClient(f"http://127.0.0.1:{port}", key, timeout=timeout, connect_timeout=1.0,
                        on_state=(lambda s, t: log.append(f"{s.value}" + (f": {t}" if t else ""))) if log is not None else None)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    srv = Server(Path(tempfile.mkdtemp()) / "l5.db", port=UP); srv.start()
    px = ThreadingHTTPServer(("127.0.0.1", PROXY), Proxy); px.daemon_threads = True
    threading.Thread(target=px.serve_forever, daemon=True).start()
    out = []

    def scenario(title, fn):
        ui = []
        t0 = time.time(); res = fn(ui); dt = time.time() - t0
        item = {"n": len(out) + 1, "title": title, "ui_states": ui, "state": res.state.value, "status": res.status, "code": res.code,
                "message": res.message, "attempts": res.attempts, "trace": res.trace, "seconds": round(dt, 1),
                "contract_issues": res.contract_issues, "request_id": res.request_id,
                "data": res.data if not isinstance(res.data, dict) else {k: res.data[k] for k in ("id", "status", "quantity") if k in res.data}}
        out.append(item); print(item["n"], title, "->", res.state.value, f"({res.attempts} спроб, {dt:.1f} с)")
        return res

    try:
        MODE.update(kind="pass")
        # 1 штатна поведінка
        scenario("Порожній список (замовлень ще немає)", lambda ui: mk(UP, log=ui).list_orders())
        r = scenario("Створення замовлення", lambda ui: mk(UP, log=ui).create_order(ORDER))
        admin("POST", "/orders/ord_001/transitions", "test-manager-key", {"to": "confirmed"})
        scenario("Другий запис + підтвердження першого", lambda ui: mk(UP, log=ui).create_order({**ORDER, "jobName": "Каталог", "quantity": 100}))
        scenario("Список зі статусами", lambda ui: mk(UP, log=ui).list_orders())
        scenario("Фільтр status=confirmed", lambda ui: mk(UP, log=ui).list_orders(status=["confirmed"]))
        # 2 помилки сервера/запиту
        scenario("Невірний ключ → 401, без повторів", lambda ui: mk(UP, key="wrong", log=ui).list_orders())
        scenario("Недопустимі дані → 422, без повторів", lambda ui: mk(UP, log=ui).create_order({**ORDER, "quantity": -5}))
        # 3 мережеві збої
        scenario("Сервіс недоступний (порт закритий)", lambda ui: mk(DEAD, log=ui).list_orders())
        MODE.update(kind="fail503", n=2)
        scenario("Тимчасовий збій: 503, 503, потім успіх", lambda ui: mk(PROXY, log=ui).list_orders())
        MODE.update(kind="delay_before", seconds=3.0)
        scenario("Повільний сервіс: читання не вкладається в тайм-аут", lambda ui: mk(PROXY, log=ui).list_orders())
        # 4 невизначений результат створення
        MODE.update(kind="delay_after", seconds=3.0)
        payload = {**ORDER, "jobName": "Невизначений результат"}
        before = len(admin("GET", "/orders?limit=100", "test-manager-key").json()["items"])
        u = scenario("Створення: сервер виконав, відповідь не дійшла (тайм-аут)", lambda ui: mk(PROXY, log=ui).create_order(payload, "demo-key-0001"))
        time.sleep(3.2)                                   # дати проксі дописати
        MODE.update(kind="pass")
        mid = len(admin("GET", "/orders?limit=100", "test-manager-key").json()["items"])
        rec = scenario("З'ясування: той самий запит із тим самим ключем", lambda ui: mk(UP, log=ui).reconcile_create(payload, u.idempotency_key))
        after = len(admin("GET", "/orders?limit=100", "test-manager-key").json()["items"])
        # антиприклад
        MODE.update(kind="delay_after", seconds=3.0)
        scenario("АНТИПРИКЛАД: сліпий повтор з новим ключем після тайм-ауту", lambda ui: mk(PROXY, log=ui).create_order({**ORDER, "jobName": "Дубль"}))
        time.sleep(3.2); MODE.update(kind="pass")
        r2 = scenario("АНТИПРИКЛАД: повтор з НОВИМ ключем", lambda ui: mk(UP, log=ui).create_order({**ORDER, "jobName": "Дубль"}))
        dubl = [i for i in admin("GET", "/orders?limit=100", "test-manager-key").json()["items"] if i["jobName"] == "Дубль"]
        summary = {"orders_before_timeout_case": before, "after_timeout_before_reconcile": mid, "after_reconcile": after,
                   "reconcile_http": rec.status, "reconcile_message": rec.message,
                   "duplicates_with_new_key": len(dubl),
                   "contract_issues_total": sum(len(o["contract_issues"]) for o in out)}
        (OUT / "scenarios.json").write_text(json.dumps({"scenarios": out, "summary": summary}, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(summary, ensure_ascii=False, indent=1))
    finally:
        px.shutdown(); srv.kill()


if __name__ == "__main__":
    main()
