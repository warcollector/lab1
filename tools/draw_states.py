"""Діаграма станів замовлення для ЛР2 -> submissions/lab02/state-diagram.png"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

POS = {"start": (0.2, 3), "draft": (2.6, 3), "confirmed": (5.5, 3), "printing": (8.4, 3),
       "ready": (11.3, 3), "cancelled": (5.5, 0.9)}
FILL = {"draft": "#E8F0FE", "confirmed": "#E6F4EA", "printing": "#FEF7E0", "ready": "#D2E3FC",
        "cancelled": "#FCE8E6"}
EDGES = [
    ("start", "draft", "POST /orders\n(client, manager)", 0.0),
    ("draft", "confirmed", "manager", 0.0),
    ("confirmed", "printing", "operator", 0.0),
    ("printing", "ready", "operator / webhook\n+ printedQuantity", 0.0),
    ("draft", "cancelled", "client / manager", 0.15),
    ("confirmed", "cancelled", "client / manager\n(до друку)", 0.0),
]
W, H = 1.7, 0.75

fig, ax = plt.subplots(figsize=(13, 4.8), dpi=150)
ax.set_xlim(-0.2, 12.4); ax.set_ylim(0, 4.35); ax.axis("off")

for name, (x, y) in POS.items():
    if name == "start":
        ax.add_patch(plt.Circle((x, y), 0.16, color="#202124"))
        continue
    ax.add_patch(FancyBboxPatch((x - W / 2, y - H / 2), W, H, boxstyle="round,pad=0.02,rounding_size=0.18",
                                fc=FILL[name], ec="#3C4043", lw=1.4))
    ax.text(x, y, name, ha="center", va="center", fontsize=12, weight="bold", family="DejaVu Sans")
    if name in ("ready", "cancelled"):
        ax.text(x, y - H / 2 - 0.2, "кінцевий", ha="center", va="top", fontsize=9, color="#5F6368")


def anchor(a, b):
    (x1, y1), (x2, y2) = POS[a], POS[b]
    r1 = 0.16 if a == "start" else None
    if abs(y1 - y2) < 0.01:
        sx = x1 + (r1 or W / 2) * (1 if x2 > x1 else -1)
        ex = x2 - W / 2 * (1 if x2 > x1 else -1)
        return (sx, y1), (ex, y2)
    return (x1 + (0.35 if x1 < x2 else 0), y1 - H / 2), (x2 - (0.5 if x1 < x2 else 0), y2 + H / 2)


for a, b, label, rad in EDGES:
    (sx, sy), (ex, ey) = anchor(a, b)
    ax.add_patch(FancyArrowPatch((sx, sy), (ex, ey), arrowstyle="-|>", mutation_scale=16, lw=1.4,
                                 color="#3C4043", connectionstyle=f"arc3,rad={rad}"))
    mx, my = (sx + ex) / 2, (sy + ey) / 2
    dy = 0.66 if abs(sy - ey) < 0.01 else 0
    dx = -0.75 if a == "draft" and b == "cancelled" else (0.85 if b == "cancelled" else 0)
    ax.text(mx + dx, my + dy, label, ha="center", va="center", fontsize=9, color="#1A73E8")

ax.text(6.1, 4.15, "Недопустимо (409 STATE_CONFLICT): draft → ready,  printing → cancelled,  ready → будь-що",
        ha="center", fontsize=9.5, color="#C5221F")
dest = Path("submissions/lab02"); dest.mkdir(parents=True, exist_ok=True)
fig.savefig(dest / "state-diagram.png", bbox_inches="tight", facecolor="white")
print("saved", dest / "state-diagram.png")
