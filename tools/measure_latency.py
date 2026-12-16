"""ЛР8: затримки на локальному стенді (один процес uvicorn + SQLite). -> submissions/lab08/latency.{json,md,png}"""
import json
import statistics
import sys
import tempfile
import threading
import time
from pathlib import Path

import httpx
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from livelab import ROOT, Server

OUT = ROOT / "submissions/lab08"
H = {"client": {"X-API-Key": "test-client-key"}, "manager": {"X-API-Key": "test-manager-key"}}
ORDER = {"jobName": "Вимір", "customer": "ТОВ Вигадана Друкарня", "format": "A5", "paperGradeId": "coated-130", "quantity": 100}
N, WARMUP = 200, 20


def pct(sorted_ms, p):
    return sorted_ms[min(len(sorted_ms) - 1, int(round(p / 100 * (len(sorted_ms) - 1))))]


def stats(samples, errors, wall=None):
    s = sorted(samples)
    r = {"n": len(s) + errors, "errors": errors, "errorRate": round(errors / max(len(s) + errors, 1), 4),
         "p50": round(pct(s, 50), 1), "p95": round(pct(s, 95), 1), "p99": round(pct(s, 99), 1), "max": round(s[-1], 1),
         "mean": round(statistics.mean(s), 1)}
    if wall:
        r["rps"] = round((len(s) + errors) / wall, 1)
    return r


def timed(c, method, uri, expect, **kw):
    t = time.perf_counter()
    try:
        r = c.request(method, uri, **kw)
        ok = r.status_code in expect
    except httpx.HTTPError:
        ok = False
    return (time.perf_counter() - t) * 1000, ok


def sequential(c, name, method, uri_fn, expect, **kw):
    for i in range(WARMUP):
        timed(c, method, uri_fn(-1 - i), expect, **(kw["fn"](-1 - i) if "fn" in kw else kw))
    samples, errs = [], 0
    for i in range(N):
        extra = kw["fn"](i) if "fn" in kw else kw
        ms, ok = timed(c, method, uri_fn(i), expect, **extra)
        samples.append(ms); errs += not ok
    return name, stats(samples, errs)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    srv = Server(Path(tempfile.mkdtemp()) / "lat.db", port=8050, logfile=OUT / "latency-server.log"); srv.start()
    res = {}
    try:
        with httpx.Client(base_url=srv.base, timeout=10) as c:
            oid = c.post("/orders", json=ORDER, headers=H["client"]).json()["id"]
            for i in range(60):                                              # наповнення для списку
                c.post("/orders", json={**ORDER, "jobName": f"Вимір {i}"}, headers=H["client"])
            specs = [
                ("GET /health", "GET", lambda i: "/health", {200}, {}),
                ("GET /ready", "GET", lambda i: "/ready", {200}, {}),
                ("GET /orders/{id}", "GET", lambda i: f"/orders/{oid}", {200}, {"headers": H["client"]}),
                ("GET /orders?limit=20", "GET", lambda i: "/orders?limit=20", {200}, {"headers": H["client"]}),
                ("GET /orders?q=Вимір", "GET", lambda i: "/orders?q=%D0%B2%D0%B8%D0%BC%D1%96%D1%80", {200}, {"headers": H["client"]}),
                ("POST /orders", "POST", lambda i: "/orders", {201}, {"fn": lambda i: {"json": ORDER, "headers": {**H["client"], "Idempotency-Key": f"lat-{i}"}}}),
                ("PATCH /orders/{id}", "PATCH", lambda i: f"/orders/{oid}", {200}, {"fn": lambda i: {"json": {"quantity": 100 + (i % 50)}, "headers": H["client"]}}),
                ("POST /webhooks/equipment", "POST", lambda i: "/webhooks/equipment", {202},
                 {"fn": lambda i: {"json": {"eventId": f"lat-ev-{i}", "type": "machine.note"}, "headers": {"X-Webhook-Secret": "test-webhook-secret"}}}),
            ]
            for name, m, u, ex, kw in specs:
                n, r = sequential(c, name, m, u, ex, **kw)
                res[n] = r; print(f"{n:28} p50={r['p50']:6} p95={r['p95']:6} p99={r['p99']:6} err={r['errors']}")
        # паралельне навантаження: 8 потоків × 50 читань і записів
        results, lock = [], threading.Lock()

        def worker(k):
            with httpx.Client(base_url=srv.base, timeout=10) as cc:
                for i in range(50):
                    if i % 5 == 0:
                        ms, ok = timed(cc, "POST", "/orders", {201}, json=ORDER, headers={**H["client"], "Idempotency-Key": f"par-{k}-{i}"})
                    else:
                        ms, ok = timed(cc, "GET", f"/orders/{oid}", {200}, headers=H["client"])
                    with lock:
                        results.append((ms, ok))
        threads = [threading.Thread(target=worker, args=(k,)) for k in range(8)]
        t0 = time.perf_counter(); [t.start() for t in threads]; [t.join() for t in threads]; wall = time.perf_counter() - t0
        res["Паралельно: 8 потоків, 80% читання / 20% запису"] = stats([m for m, ok in results if ok], sum(not ok for _, ok in results), wall)
        r = res["Паралельно: 8 потоків, 80% читання / 20% запису"]
        print("parallel", r)
        met = httpx.get(srv.base + "/metrics", headers=H["manager"]).json()
    finally:
        srv.kill()
    (OUT / "latency.json").write_text(json.dumps({"results": res, "metrics": met, "samplesPerEndpoint": N}, ensure_ascii=False, indent=2), encoding="utf-8")
    names = list(res)[:-1]
    fig, ax = plt.subplots(figsize=(9, 4.6), dpi=140)
    y = range(len(names)); ax.barh([i + 0.2 for i in y], [res[n]["p50"] for n in names], 0.38, label="p50", color="#1A73E8")
    ax.barh([i - 0.2 for i in y], [res[n]["p95"] for n in names], 0.38, label="p95", color="#E37400")
    ax.set_yticks(list(y)); ax.set_yticklabels(names, fontsize=8); ax.invert_yaxis(); ax.set_xlabel("мс (менше — краще)")
    ax.set_title("Затримка відповіді, локальний стенд (200 послідовних запитів на операцію)", fontsize=10)
    ax.legend(); ax.grid(axis="x", alpha=0.3); fig.tight_layout(); fig.savefig(OUT / "latency.png", facecolor="white")


if __name__ == "__main__":
    main()
