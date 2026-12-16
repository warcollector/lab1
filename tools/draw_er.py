"""ER-діаграма бази даних для ЛР4 -> submissions/lab04/er-diagram.png"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle

TABLES = {
    "paper_grades": (0.2, 3.6, ["PK id TEXT", "name TEXT", "gsm INTEGER", "available INTEGER"]),
    "orders": (6.3, 0.4, ["PK seq INTEGER AUTOINCREMENT", "UQ id TEXT  (ord_001)", "job_name TEXT", "customer TEXT",
                          "format TEXT", "FK paper_grade_id → paper_grades.id", "quantity INTEGER  CHECK > 0",
                          "printed_quantity INTEGER  CHECK ≥ 0", "note TEXT", "status TEXT", "owner TEXT",
                          "created_at TEXT", "updated_at TEXT", "version INTEGER"]),
    "transitions": (12.4, 3.0, ["PK id INTEGER AUTOINCREMENT", "FK order_id → orders.id", "from_status TEXT",
                                "to_status TEXT", "at TEXT", "actor TEXT", "reason TEXT"]),
    "idempotency_keys": (0.2, 0.2, ["PK key TEXT", "PK owner TEXT", "order_id TEXT", "created_at TEXT",
                                    "body_hash TEXT"]),
    "processed_events": (12.4, 0.2, ["PK event_id TEXT", "received_at TEXT"]),
}
W, LH = 4.4, 0.34
fig, ax = plt.subplots(figsize=(17.5, 6.9), dpi=140)
ax.set_xlim(0, 17.2); ax.set_ylim(0, 6.5); ax.axis("off")
geom = {}
for name, (x, y, cols) in TABLES.items():
    h = LH * (len(cols) + 1.3)
    top = y + h
    ax.add_patch(Rectangle((x, y), W, h, fc="white", ec="#3C4043", lw=1.5))
    ax.add_patch(Rectangle((x, top - LH * 1.3), W, LH * 1.3, fc="#D9E2F3", ec="#3C4043", lw=1.5))
    ax.text(x + W / 2, top - LH * 0.65, name, ha="center", va="center", weight="bold", fontsize=11)
    for i, c in enumerate(cols):
        ax.text(x + 0.12, top - LH * (1.9 + i), c, va="center", fontsize=8.6, family="DejVu Sans" if False else "monospace")
    geom[name] = (x, y, h)


def arrow(a, b, label, rad=0.0, a_side="r", b_side="l", dy_a=0.0, dy_b=0.0):
    ax_, ay_, ah = geom[a]; bx, by, bh = geom[b]
    p1 = (ax_ + (W if a_side == "r" else 0), ay_ + ah / 2 + dy_a)
    p2 = (bx + (W if b_side == "r" else 0), by + bh / 2 + dy_b)
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=15, lw=1.4, color="#1A73E8",
                                 connectionstyle=f"arc3,rad={rad}"))
    ax.text((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2 + 0.25, label, ha="center", fontsize=9, color="#1A73E8")


arrow("orders", "paper_grades", "N : 1", rad=0.0, a_side="l", b_side="r", dy_a=0.55, dy_b=-0.1)
arrow("transitions", "orders", "N : 1  (журнал)", rad=-0.15, a_side="l", b_side="r", dy_a=-0.4, dy_b=0.4)
ax.text(2.4, 2.55, "order_id — логічне посилання без FK;\nзапис ключа видаляється разом із замовленням",
        fontsize=8.5, color="#5F6368", ha="center")
ax.text(14.6, 2.35, "дедуплікація подій обладнання", fontsize=8.5, color="#5F6368", ha="center")
ax.text(8.6, 6.25, "Схема даних (SQLite, версія схеми 2): журнал переходів пишеться в одній транзакції зі зміною статусу",
        ha="center", fontsize=11)
Path("submissions/lab04").mkdir(parents=True, exist_ok=True)
fig.savefig("submissions/lab04/er-diagram.png", bbox_inches="tight", facecolor="white")
print("saved")
