"""Допоміжне для ЛР3/ЛР4: запуск справжнього сервера окремим процесом і журнал запитів."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
KEYS = {"client": "test-client-key", "manager": "test-manager-key", "operator": "test-operator-key", "client2": "test-client2-key"}
SHOW = ["content-type", "location", "etag", "allow", "x-request-id", "www-authenticate"]


class Server:
    def __init__(self, db_path, port=8010, logfile=None, extra_env=None, module="app.main:app"):
        self.module = module
        self.db, self.port, self.proc, self.logfile, self.extra_env = str(db_path), port, None, logfile, extra_env or {}
        self.base = f"http://127.0.0.1:{port}"

    def start(self):
        env = {**os.environ, "DB_PATH": self.db, "PYTHONIOENCODING": "utf-8", **self.extra_env}
        out = open(self.logfile, "ab") if self.logfile else subprocess.DEVNULL
        self.proc = subprocess.Popen([sys.executable, "-m", "uvicorn", self.module, "--port", str(self.port),
                                      "--log-level", "info"], cwd=ROOT, env=env,
                                     stdout=out, stderr=subprocess.STDOUT)
        for _ in range(60):
            try:
                if httpx.get(self.base + "/health", timeout=1).status_code == 200:
                    return
            except httpx.HTTPError:
                time.sleep(0.25)
        raise RuntimeError("сервер не стартував")

    def kill(self):
        """Жорстка зупинка процесу (як аварійний перезапуск) — без «чемного» завершення."""
        if self.proc:
            self.proc.kill(); self.proc.wait(); self.proc = None


class Log:
    def __init__(self, server):
        self.items, self.base = [], server.base

    def call(self, title, method, uri, who=None, body=None, headers=None):
        h = {"Accept": "application/json", **(headers or {})}
        if body is not None:
            h["Content-Type"] = "application/json"
        if who:
            h["X-API-Key"] = KEYS[who]
        r = httpx.request(method, self.base + uri, headers=h, json=body, timeout=10)
        try:
            data = r.json()
        except ValueError:
            data = r.text
        self.items.append({
            "n": len(self.items) + 1, "title": title, "method": method, "uri": uri,
            "requestHeaders": {k: ("test-***-key" if k == "X-API-Key" else v) for k, v in h.items()},
            "requestBody": body, "status": r.status_code, "reason": r.reason_phrase,
            "responseHeaders": {k: r.headers[k] for k in SHOW if k in r.headers}, "responseBody": data})
        return r


def save(items, folder: Path, name="observations", extra=None):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.json").write_text(json.dumps({"requests": items, **(extra or {})}, ensure_ascii=False,
                                                     indent=2), encoding="utf-8")
    md = [f"# Журнал запитів ({name})\n"]
    for o in items:
        md.append(f"## {o['n']}. {o['title']}\n\n```http\n{o['method']} {o['uri']} HTTP/1.1")
        md += [f"{k}: {v}" for k, v in o["requestHeaders"].items()]
        if o["requestBody"] is not None:
            md.append("\n" + json.dumps(o["requestBody"], ensure_ascii=False))
        md.append(f"\nHTTP/1.1 {o['status']} {o['reason']}")
        md += [f"{k}: {v}" for k, v in o["responseHeaders"].items()]
        if o["responseBody"] not in ("", None):
            md.append("\n" + json.dumps(o["responseBody"], ensure_ascii=False, indent=2))
        md.append("```\n")
    (folder / f"{name}.md").write_text("\n".join(md), encoding="utf-8")
