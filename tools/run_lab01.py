"""ЛР1: виконує запити до запущеного сервісу і зберігає спостереження (метод, URI, заголовки, код, тіло).

Запуск (сервіс має працювати на :8000 з чистою БД):
    python tools/run_lab01.py  ->  submissions/lab01/observations.json і observations.md
"""
import json
from pathlib import Path

import httpx

BASE = "http://127.0.0.1:8000"
C, M = {"X-API-Key": "test-client-key"}, {"X-API-Key": "test-manager-key"}
J = {"Content-Type": "application/json", "Accept": "application/json"}
ORDER = {"jobName": "Буклет до конференції", "customer": "ТОВ Вигадана Друкарня", "format": "A5",
         "paperGradeId": "coated-130", "quantity": 500}
SHOW_RESP = ["content-type", "location", "etag", "allow", "x-request-id", "cache-control"]

STEPS = [
    ("Читання довідника матеріалів", "GET", "/paper-grades", {"Accept": "application/json"}, None),
    ("Створення замовлення", "POST", "/orders", {**J, **C, "Idempotency-Key": "lab1-try-1"}, ORDER),
    ("Повтор створення з тим самим ключем", "POST", "/orders", {**J, **C, "Idempotency-Key": "lab1-try-1"}, ORDER),
    ("Читання картки", "GET", "/orders/ord_001", {"Accept": "application/json", **C}, None),
    ("Умовне читання (If-None-Match)", "GET", "/orders/ord_001", {**C, "If-None-Match": '"ord_001-v1"'}, None),
    ("Часткова зміна з If-Match", "PATCH", "/orders/ord_001", {**J, **C, "If-Match": '"ord_001-v1"'},
     {"quantity": 700}),
    ("Зміна зі застарілим ETag", "PATCH", "/orders/ord_001", {**J, **C, "If-Match": '"ord_001-v1"'},
     {"quantity": 900}),
    ("Підтвердження менеджером", "POST", "/orders/ord_001/transitions", {**J, **M}, {"to": "confirmed"}),
    ("Недопустимий перехід confirmed → ready", "POST", "/orders/ord_001/transitions", {**J, **M},
     {"to": "ready", "printedQuantity": 1}),
    ("Невалідний наклад (0)", "POST", "/orders", {**J, **C}, {**ORDER, "quantity": 0}),
    ("Запит без ключа", "GET", "/orders", {"Accept": "application/json"}, None),
    ("Неіснуюче замовлення", "GET", "/orders/ord_999", {**M}, None),
    ("Недозволений метод", "PUT", "/orders", {**M}, None),
    ("Список із фільтром", "GET", "/orders?status=draft&status=confirmed&limit=2", {**M}, None),
]


def main():
    out = []
    with httpx.Client(base_url=BASE, timeout=5) as http:
        for i, (title, method, uri, headers, body) in enumerate(STEPS, 1):
            r = http.request(method, uri, headers=headers, json=body)
            try:
                resp_body = r.json()
            except ValueError:
                resp_body = r.text
            out.append({
                "n": i, "title": title, "method": method, "uri": uri,
                "requestHeaders": {k: ("test-***-key" if k == "X-API-Key" else v) for k, v in headers.items()},
                "requestBody": body, "status": r.status_code, "reason": r.reason_phrase,
                "responseHeaders": {k: r.headers[k] for k in SHOW_RESP if k in r.headers},
                "responseBody": resp_body,
            })
    dest = Path("submissions/lab01"); dest.mkdir(parents=True, exist_ok=True)
    (dest / "observations.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    md = ["# ЛР1 — журнал запитів\n"]
    for o in out:
        md.append(f"## {o['n']}. {o['title']}\n\n```http\n{o['method']} {o['uri']} HTTP/1.1")
        md += [f"{k}: {v}" for k, v in o["requestHeaders"].items()]
        if o["requestBody"] is not None:
            md.append("\n" + json.dumps(o["requestBody"], ensure_ascii=False))
        md.append(f"\nHTTP/1.1 {o['status']} {o['reason']}")
        md += [f"{k}: {v}" for k, v in o["responseHeaders"].items()]
        if o["responseBody"] not in ("", None):
            md.append("\n" + json.dumps(o["responseBody"], ensure_ascii=False, indent=2))
        md.append("```\n")
    (dest / "observations.md").write_text("\n".join(md), encoding="utf-8")
    for o in out:
        print(o["n"], o["method"], o["uri"], o["status"])


if __name__ == "__main__":
    main()
