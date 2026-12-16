"""ЛР8: наскрізна перевірка двома справжніми процесами (сервіс + симулятор) з нуля, на вільних портах."""
import socket
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
from livelab import Server  # noqa: E402
import demo  # noqa: E402


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0)); return s.getsockname()[1]


@pytest.mark.e2e
def test_full_order_cycle_with_real_processes(tmp_path):
    api_p, sim_p = free_port(), free_port()
    env = {"CALLBACK_URL": f"http://127.0.0.1:{api_p}/webhooks/equipment", "SIMULATOR_URL": f"http://127.0.0.1:{sim_p}"}
    api = Server(tmp_path / "e2e.db", port=api_p, extra_env=env)
    sim = Server(tmp_path / "x.db", port=sim_p, extra_env=env, module="simulator.main:app")
    api.start(); sim.start()
    try:
        out = demo.run(api.base, sim.base, say=lambda *_: None)
    finally:
        api.kill(); sim.kill()
    assert out["ok"], out["steps"]
    assert out["history"] == ["draft", "confirmed", "printing", "ready"]
    assert [e["outcome"] for e in out["events"]].count("applied") == 1      # дубль webhook не створив другого запису
