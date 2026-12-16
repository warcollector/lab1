"""Демонстраційний ланцюжок ЛР8: клієнт створює замовлення -> сервіс зберігає -> симулятор надсилає стан -> клієнт бачить оновлення.
Працює з уже запущеними сервісами. Налаштування — лише змінні середовища (справжніх секретів немає):
  API_URL, SIM_URL, API_KEY (ключ клієнта), DEMO_MANAGER_KEY, DEMO_OPERATOR_KEY — тестові значення за замовчуванням."""
import os
import sys
import time
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from client.orders_client import OrdersClient, State  # noqa: E402

ORDER = {"jobName": "Демо: буклет", "customer": "ТОВ Вигадана Друкарня", "format": "A5", "paperGradeId": "coated-130", "quantity": 100}


def run(api_url=None, sim_url=None, say=print) -> dict:
    api_url = (api_url or os.getenv("API_URL", "http://127.0.0.1:8000")).rstrip("/")
    sim_url = (sim_url or os.getenv("SIM_URL", "http://127.0.0.1:8001")).rstrip("/")
    mgr = {"X-API-Key": os.getenv("DEMO_MANAGER_KEY", "test-manager-key")}
    opr = {"X-API-Key": os.getenv("DEMO_OPERATOR_KEY", "test-operator-key")}
    client = OrdersClient(api_url, os.getenv("API_KEY", "test-client-key"))
    out, t0 = {"steps": []}, time.time()

    def step(n, text):
        line = f"[{time.time() - t0:5.1f} с] {n}. {text}"
        out["steps"].append(line); say(line)

    r = httpx.get(f"{api_url}/ready", timeout=5)
    step(1, f"готовність сервісу: HTTP {r.status_code} {r.json()}"); out["ready"] = r.status_code == 200
    created = client.create_order(ORDER)
    oid = created.data["id"]
    step(2, f"клієнт створив замовлення {oid}: стан клієнта «{created.state.value}», HTTP {created.status}, статус {created.data['status']}")
    out["created"] = created.state is State.DATA
    lst = client.list_orders()
    step(3, "клієнт бачить у списку: " + ", ".join(f"{o['id']}={o['status']}" for o in lst.data))
    r = httpx.post(f"{api_url}/orders/{oid}/transitions", json={"to": "confirmed"}, headers=mgr, timeout=5)
    step(4, f"менеджер підтвердив: HTTP {r.status_code}")
    r = httpx.post(f"{api_url}/orders/{oid}/transitions", json={"to": "printing"}, headers=opr, timeout=5)
    step(5, f"оператор запустив друк: HTTP {r.status_code}")
    job = httpx.post(f"{sim_url}/jobs", json={"orderId": oid, "quantity": ORDER["quantity"]}, timeout=5)
    step(6, f"завдання передано симулятору: HTTP {job.status_code}, {job.json()['id']}")
    seen, final = [], None
    for _ in range(40):                                              # клієнт опитує список, поки статус не зміниться
        cur = {o["id"]: o["status"] for o in client.list_orders().data}.get(oid)
        if not seen or seen[-1] != cur:
            seen.append(cur); step(7, f"клієнт бачить статус {oid}: {cur}")
        if cur == "ready":
            final = cur; break
        time.sleep(0.5)
    out["final_status"] = final
    hist = [h["toStatus"] for h in httpx.get(f"{api_url}/orders/{oid}/transitions", headers=mgr, timeout=5).json()]
    step(8, "історія переходів: " + " → ".join(hist)); out["history"] = hist
    ev = httpx.get(f"{api_url}/integration/events", headers=mgr, timeout=5).json()["items"]
    mine = [e for e in ev if e["orderId"] == oid]
    step(9, "прийняті події обладнання: " + "; ".join(f"{e['type']} via {e['source']} → {e['outcome']}" for e in mine))
    out["events"] = mine
    m = httpx.get(f"{api_url}/metrics", headers=mgr, timeout=5).json()
    step(10, f"метрики: запитів {m['requests']}, частка 5xx {m['errorRate5xx']}, середня тривалість {m['avgMs']} мс")
    out["ok"] = bool(out["ready"] and out["created"] and final == "ready" and hist.count("ready") == 1)
    step(11, "РЕЗУЛЬТАТ: " + ("повний цикл пройдено" if out["ok"] else "ЦИКЛ НЕ ПРОЙДЕНО"))
    return out


if __name__ == "__main__":
    sys.exit(0 if run()["ok"] else 1)
