#!/usr/bin/env python3
"""Figure 5: benchmark task-duration landscape (Sec 7), from real sourced data.

Reads artifacts/benchmark_durations.csv (hand-curated, each row sourced to a
specific paper -- see that file's `source`/`source_url` columns and
benchmark_durations_notes.md for what was NOT included and why). This is
deliberately a small, honest figure: most agentic benchmarks do not report a
human-time-to-complete baseline at all, and we did not estimate ones that
aren't stated in a primary source.
"""

import csv
import shutil
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parents[2]
CSV = ROOT / "artifacts" / "benchmark_durations.csv"
FIGS = ROOT / "draft" / "figures"
LATEX_FIGS = ROOT / "draft" / "latex" / "figures"
FIGS.mkdir(parents=True, exist_ok=True)
LATEX_FIGS.mkdir(parents=True, exist_ok=True)

DOMAIN_COLOR = {
    "General assistant": "#4a3aa7",
    "Software / ML engineering": "#008300",
    "Software engineering": "#eda100",
}
TEXT_PRIMARY, TEXT_SECONDARY = "#0b0b0b", "#52514e"
GRID = "#eceae6"

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
    "font.size": 9.5,
})

rows = list(csv.DictReader(open(CSV)))
rows.sort(key=lambda r: float(r["human_minutes_low"]))

fig, ax = plt.subplots(figsize=(7.2, 3.4), dpi=300)

for i, r in enumerate(rows):
    lo, hi = float(r["human_minutes_low"]), float(r["human_minutes_high"])
    color = DOMAIN_COLOR[r["domain"]]
    y = i
    if hi > lo:
        ax.plot([lo, hi], [y, y], color=color, linewidth=5, alpha=0.35,
                solid_capstyle="round")
        ax.plot([lo, hi], [y, y], color=color, linewidth=1.3, alpha=0.9)
    ax.scatter([lo], [y], color=color, s=46, zorder=5, edgecolor="white", linewidth=0.8)
    if hi > lo:
        ax.scatter([hi], [y], color=color, s=46, zorder=5, edgecolor="white", linewidth=0.8)
    label = r["benchmark"]
    ax.text(lo * 0.78 if hi == lo else lo * 0.9, y, label, ha="right", va="center",
            fontsize=8.3, color=TEXT_PRIMARY)

ax.set_xscale("log")
ax.set_xlim(3, 3000)
xticks = [5, 10, 30, 60, 240, 1440]
xticklabels = ["5 min", "10 min", "30 min", "1 hr", "4 hr", "1 day"]
ax.set_xticks(xticks)
ax.set_xticklabels(xticklabels)
ax.set_ylim(-1, len(rows))
ax.set_yticks([])
ax.grid(axis="x", which="major", color=GRID, linewidth=0.9, zorder=0)
ax.set_axisbelow(True)
for s in ["top", "right", "left"]:
    ax.spines[s].set_visible(False)
ax.spines["bottom"].set_color("#b8b5ae")
ax.set_xlabel("Human time to complete one task instance (log scale)", color=TEXT_SECONDARY)

handles = [plt.Line2D([0], [0], marker="o", linestyle="", color=c, label=d,
                       markeredgecolor="white", markeredgewidth=0.8)
           for d, c in DOMAIN_COLOR.items() if d in {r["domain"] for r in rows}]
ax.legend(handles=handles, loc="upper left", frameon=False, fontsize=8, handletextpad=0.5)

ax.text(0.995, -0.30, "Dot = point estimate; bar = reported/illustrative range. Sources: artifacts/benchmark_durations.csv",
        transform=ax.transAxes, ha="right", va="top", fontsize=6.6, color=TEXT_SECONDARY,
        style="italic")

fig.tight_layout()
out = FIGS / "figure5_benchmark_duration.png"
fig.savefig(out, facecolor="white", bbox_inches="tight", dpi=300)
shutil.copy2(out, LATEX_FIGS / "figure5_benchmark_duration.png")
print(f"wrote {out}")
