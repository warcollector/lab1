"""ЛР8: запуск З НУЛЯ. Клонує закомічений стан, створює нове віртуальне середовище, ставить залежності з requirements.txt,
проганяє тести, запускає обидва сервіси лише зі змінними середовища (без .env і справжніх секретів) і відтворює демо-ланцюжок.
Журнал -> submissions/lab08/clean_run.log"""
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "submissions/lab08/clean_run.log"
lines = []


def say(t=""):
    print(t); lines.append(t)


def run(cmd, cwd, env, timeout=900):
    t = time.time()
    p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    return p, time.time() - t


def main():
    work = Path(tempfile.mkdtemp(prefix="cleanrun_"))
    clone = work / "repo"
    say(f"Каталог чистого запуску: {work.name} (новий, порожній)")
    p, dt = run(["git", "clone", "-q", str(ROOT), str(clone)], work, os.environ.copy())
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=clone, capture_output=True, text=True).stdout.strip()
    say(f"1. git clone (закомічений стан {commit}): код {p.returncode}, {dt:.1f} с")
    say(f"   файл .env у клоні: {'є' if (clone / '.env').exists() else 'немає'}; *.db у клоні: {len(list(clone.glob('*.db')))}")
    p, dt = run([sys.executable, "-m", "venv", str(work / "venv")], work, os.environ.copy())
    py = work / "venv" / "Scripts" / "python.exe"
    if not py.exists():
        py = work / "venv" / "bin" / "python"
    say(f"2. нове віртуальне середовище: код {p.returncode}, {dt:.1f} с")
    # мінімальне середовище: жодних змінних проєкту, ключів чи секретів
    base = {k: v for k, v in os.environ.items() if k.upper() in ("PATH", "SYSTEMROOT", "TEMP", "TMP", "COMSPEC", "PATHEXT", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "HOME")}
    base["PYTHONIOENCODING"] = "utf-8"
    p, dt = run([str(py), "-m", "pip", "install", "-q", "--disable-pip-version-check", "-r", "requirements.txt"], clone, base)
    say(f"3. pip install -r requirements.txt: код {p.returncode}, {dt:.1f} с")
    if p.returncode:
        say(p.stderr[-1500:]); finish(); return 1
    p, dt = run([str(py), "-m", "pytest", "-q", "-p", "no:cacheprovider"], clone, base)
    say(f"4. pytest у чистому середовищі: код {p.returncode}, {dt:.1f} с")
    say("   " + (p.stdout.strip().splitlines() or [""])[-1])
    # запуск сервісів лише змінними середовища
    db = work / "clean.db"
    env = {**base, "DB_PATH": str(db), "SIMULATOR_URL": "http://127.0.0.1:8061", "CALLBACK_URL": "http://127.0.0.1:8060/webhooks/equipment"}
    api = subprocess.Popen([str(py), "-m", "uvicorn", "app.main:app", "--port", "8060", "--log-level", "warning"], cwd=clone, env=env)
    sim = subprocess.Popen([str(py), "-m", "uvicorn", "simulator.main:app", "--port", "8061", "--log-level", "warning"], cwd=clone, env=env)
    try:
        import httpx
        for _ in range(80):
            try:
                if httpx.get("http://127.0.0.1:8060/ready", timeout=1).status_code == 200 and httpx.get("http://127.0.0.1:8061/health", timeout=1).status_code == 200:
                    break
            except httpx.HTTPError:
                time.sleep(0.25)
        say("5. сервіси запущено: GET /ready → " + str(httpx.get("http://127.0.0.1:8060/ready").json()))
        denv = {**env, "API_URL": "http://127.0.0.1:8060", "SIM_URL": "http://127.0.0.1:8061"}
        p, dt = run([str(py), "tools/demo.py"], clone, denv, timeout=120)
        say(f"6. демо-ланцюжок (tools/demo.py): код {p.returncode}, {dt:.1f} с")
        for ln in p.stdout.strip().splitlines():
            say("   " + ln)
    finally:
        for pr in (api, sim):
            pr.kill(); pr.wait()
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(api.pid)], capture_output=True)
    shutil.rmtree(work, ignore_errors=True)
    finish()
    return p.returncode


def finish():
    LOG.parent.mkdir(parents=True, exist_ok=True)
    LOG.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
