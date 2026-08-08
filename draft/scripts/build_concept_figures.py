#!/usr/bin/env python3
"""Concept diagrams for the survey (Figures 1, 3, 4).

No image-generation tool is available in this environment, so these are
built as clean, programmatic matplotlib diagrams (rounded cards, flat
fills, no icons) instead of the GPT-image renders PLAN.md originally
specified -- a disclosed deviation, not an oversight (see CLAUDE.md /
memory). Every label names a real system cited in the corresponding
main.md section; nothing here is decorative filler.

Design notes (per the dataviz skill): where a figure's x/y axis is
itself a magnitude (uncertainty increasing in Fig 3, persistence
increasing in Fig 4), the stops are rendered as a sequential light->dark
tint ramp in that category's hue rather than flat repeated fills, so the
color itself encodes the progression instead of just decorating it.
Figure 1's axes are categorical (six unrelated categories x three
qualitatively different loci), so it keeps flat per-category fills.

Outputs (also copied into draft/latex/figures/):
  figure1_taxonomy_grid.png     Sec 2.3 taxonomy: 6 categories x horizon-locus axis
  figure3_planning_spectrum.png Sec 3 concept: plan-first <-> interleaved <-> search
  figure4_memory_hierarchy.png  Sec 4 concept: context / external / weights tiers
"""

import shutil
from pathlib import Path

from PIL import Image

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[2]
FIGS = ROOT / "draft" / "figures"
LATEX_FIGS = ROOT / "draft" / "latex" / "figures"
FIGS.mkdir(parents=True, exist_ok=True)
LATEX_FIGS.mkdir(parents=True, exist_ok=True)

COLOR = {
    "planning": "#2a78d6",
    "memory": "#1baf7a",
    "execution": "#eda100",
    "training": "#008300",
    "evaluation": "#4a3aa7",
    "foundations": "#5a5652",
}
TEXT_PRIMARY, TEXT_SECONDARY = "#0b0b0b", "#52514e"
TEXT_MUTED = "#8a877f"
CARD_BG = "#fbfaf7"
BORDER = "#d8d7d2"

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
    "font.size": 9,
})


def trim_to_content(path, pad_px=24, white_thresh=250):
    """matplotlib's bbox_inches='tight' crops to the *axes* extent (its
    background patch counts as content even when white), not to the true
    ink bounding box -- this leaves asymmetric blank margins whenever a
    figure's axes span more empty space on one side than the other (e.g.
    a right-aligned label column). Re-crop to the actual non-white pixel
    bounds, then re-pad symmetrically, so every figure is centered on its
    own content regardless of how its axes were laid out."""
    im = Image.open(path).convert("RGB")
    arr = np.array(im)
    is_content = np.any(arr < white_thresh, axis=2)
    if not is_content.any():
        return
    ys, xs = np.where(is_content)
    x0, x1 = max(xs.min() - pad_px, 0), min(xs.max() + pad_px, arr.shape[1])
    y0, y1 = max(ys.min() - pad_px, 0), min(ys.max() + pad_px, arr.shape[0])
    im.crop((x0, y0, x1, y1)).save(path)


def save_figure(fig, filename):
    out = FIGS / filename
    fig.savefig(out, facecolor="white", bbox_inches="tight", dpi=300)
    trim_to_content(out)
    shutil.copy2(out, LATEX_FIGS / filename)
    print(f"wrote {out}")


def rounded_card(ax, x, y, w, h, color, alpha=0.12, edge_alpha=0.9, lw=1.3,
                  zorder=2):
    box = FancyBboxPatch((x, y), w, h,
                          boxstyle="round,pad=0.006,rounding_size=0.018",
                          linewidth=lw, mutation_aspect=1, zorder=zorder)
    box.set_facecolor((*matplotlib.colors.to_rgb(color), alpha))
    box.set_edgecolor((*matplotlib.colors.to_rgb(color), edge_alpha))
    ax.add_patch(box)
    return box


def na_card(ax, x, y, w, h, color, label):
    """A structurally-empty cell: hatched, muted, explicitly labeled --
    distinct from an unpopulated one, per the round-4 review's ask that
    the reader not have to infer 'empty by construction' from a caption
    alone."""
    box = FancyBboxPatch((x, y), w, h,
                          boxstyle="round,pad=0.006,rounding_size=0.018",
                          linewidth=1.0, hatch="////", zorder=2)
    box.set_facecolor((*matplotlib.colors.to_rgb(color), 0.045))
    box.set_edgecolor((*matplotlib.colors.to_rgb(color), 0.30))
    ax.add_patch(box)
    ax.text(x + w / 2, y + h / 2, label, ha="center", va="center",
            fontsize=7.2, color=TEXT_MUTED, style="italic", linespacing=1.4,
            zorder=3)


def sequential_tints(hex_color, n, light=0.88, dark=0.30):
    """n solid colors from a pale tint to a saturated one, same hue.
    `dark` is the white-fraction at the final stop (not 0) so dark text
    stays legible on every stop, including the last."""
    base = np.array(matplotlib.colors.to_rgb(hex_color))
    white = np.array([1.0, 1.0, 1.0])
    out = []
    for i in range(n):
        t = i / max(n - 1, 1)
        mix = light + (dark - light) * t
        out.append(tuple(white * mix + base * (1 - mix)))
    return out


def gradient_track(ax, x0, x1, y, height, hex_color, light=0.90, dark=0.35,
                    zorder=1):
    """A thin horizontal bar, pale-to-saturated left to right, clipped to
    a rounded-rect path -- the 'spectrum' the stops sit on."""
    base = np.array(matplotlib.colors.to_rgb(hex_color))
    white = np.array([1.0, 1.0, 1.0])
    n = 256
    ramp = np.array([white * (light + (dark - light) * (i / (n - 1))) +
                      base * (1 - (light + (dark - light) * (i / (n - 1))))
                      for i in range(n)])
    img = ramp.reshape(1, n, 3)
    im = ax.imshow(img, extent=(x0, x1, y - height / 2, y + height / 2),
                    aspect="auto", zorder=zorder, interpolation="bilinear")
    # clip to a rounded pill so the gradient reads as a track, not a bar chart
    pill = FancyBboxPatch((x0, y - height / 2), x1 - x0, height,
                           boxstyle=f"round,pad=0,rounding_size={height/2}",
                           transform=ax.transData)
    im.set_clip_path(pill)


# =====================================================================
# Figure 1: Taxonomy grid -- 6 categories x horizon-bearing locus (Sec 2.3)
# =====================================================================
cats = ["planning", "memory", "execution", "training", "evaluation", "foundations"]
cat_label = {
    "planning": "Planning &\ndecomposition",
    "memory": "Memory & context\nmanagement",
    "execution": "Execution control\n& recovery",
    "training": "Training for\nlong horizons",
    "evaluation": "Evaluation &\nmeasurement",
    "foundations": "Foundations,\nlimits & safety",
}
loci = ["Within-context", "Within-task,\nbeyond-context", "Cross-task,\npersistent"]

# representative systems per (category, locus) cell -- every name is cited
# in the corresponding main.md section
cell_examples = {
    ("planning", 0): "Tree-of-Thought\nsearch",
    ("planning", 1): "Plan-and-Act;\nPIVOT",
    ("planning", 2): "AgentEvolver;\nstructured experience\ngeneration",
    ("memory", 0): "Cognitive Workspace",
    ("memory", 1): "Context-Folding; ACON;\nGit Context Controller",
    ("memory", 2): "MemGPT; A-MEM;\nWebCoach; MemPO",
    ("execution", 0): "ReAct loop",
    ("execution", 1): "Multi-agent\norchestration (Agent S2)",
    ("execution", 2): "SEAgent; ViReSkill\n(skill memory)",
    ("training", 0): "Process reward\nmodels (single step)",
    ("training", 1): "Segment / graph-based\ncredit assignment",
    ("training", 2): "Self-evolving\npolicies (Q-Evolve)",
    ("evaluation", 0): "(legacy single-step\nQA -- anchor only)",
    ("evaluation", 1): "SWE-bench; WebArena;\nOSWorld; GAIA",
    ("evaluation", 2): "ELL benchmark;\nSWE-Bench-CL",
    ("foundations", 1): "Strained coherence;\ncoherence collapse;\ngoal drift; governance decay",
    ("foundations", 2): "EvoAgentBench",
}
NA_CELLS = {("foundations", 0): "N/A --\npresupposes\nmulti-step"}

fig, ax = plt.subplots(figsize=(9.2, 6.4), dpi=300)
n_rows, n_cols = len(cats), len(loci)
cell_w, cell_h = 1.0, 1.0
gap = 0.08
label_col_w = 1.55
label_row_h = 0.62

total_w = label_col_w + n_cols * (cell_w + gap)
total_h = label_row_h + n_rows * (cell_h + gap)

# column headers
for j, lab in enumerate(loci):
    x = label_col_w + j * (cell_w + gap)
    y = n_rows * (cell_h + gap)
    ax.text(x + cell_w / 2, y + label_row_h * 0.5, lab, ha="center", va="center",
            fontsize=9.3, fontweight="bold", color=TEXT_PRIMARY)

# row labels + cells
for i, cat in enumerate(cats):
    y = (n_rows - 1 - i) * (cell_h + gap)
    ax.text(label_col_w - 0.12, y + cell_h / 2, cat_label[cat], ha="right", va="center",
            fontsize=9.3, fontweight="bold", color=COLOR[cat])
    for j in range(n_cols):
        x = label_col_w + j * (cell_w + gap)
        if (cat, j) in NA_CELLS:
            na_card(ax, x, y, cell_w, cell_h, COLOR[cat], NA_CELLS[(cat, j)])
            continue
        rounded_card(ax, x, y, cell_w, cell_h, COLOR[cat], alpha=0.10)
        txt = cell_examples.get((cat, j), "")
        ax.text(x + cell_w / 2, y + cell_h / 2, txt, ha="center", va="center",
                fontsize=7.6, color=TEXT_PRIMARY, linespacing=1.35)

ax.set_xlim(0, total_w)
ax.set_ylim(0, total_h)
ax.set_xticks([])
ax.set_yticks([])
for s in ax.spines.values():
    s.set_visible(False)
fig.tight_layout()
save_figure(fig, "figure1_taxonomy_grid.png")
plt.close(fig)

# =====================================================================
# Figure 3: planning strategy spectrum (Sec 3)
# =====================================================================
fig, ax = plt.subplots(figsize=(8.8, 3.7), dpi=300)
C = COLOR["planning"]

stops = [
    (1.3, "Plan-then-execute", "PoTable; Tree-of-Code"),
    (3.6, "Interleaved\n(plan-observe-replan)", "Plan-and-Act; ReAgent;\nschema-based planning"),
    (6.0, "Search-based", "CheMatAgent; SELT"),
    (8.3, "World models\n(lookahead)", "WALL-E; MobileDreamer;\nToolVerse"),
]
tints = sequential_tints(C, len(stops), light=0.90, dark=0.42)
track_y = 2.62
track_h = 0.16

gradient_track(ax, 0.55, 9.45, track_y, track_h, C, light=0.90, dark=0.35, zorder=1)

for (x, name, examples), tint in zip(stops, tints):
    card_h = 1.0
    card_y = 2.98
    rounded_card(ax, x - 0.88, card_y, 1.76, card_h, C, alpha=0.0, lw=0, zorder=2)
    # solid tint fill drawn directly (rounded_card's alpha-blend path
    # would wash out these already-light solid colors)
    box = FancyBboxPatch((x - 0.88, card_y), 1.76, card_h,
                          boxstyle="round,pad=0.006,rounding_size=0.024",
                          linewidth=1.1, facecolor=tint,
                          edgecolor=(*matplotlib.colors.to_rgb(C), 0.55),
                          zorder=3)
    ax.add_patch(box)
    ax.text(x, card_y + card_h - 0.22, name, ha="center", va="top", fontsize=8.4,
            fontweight="bold", color=TEXT_PRIMARY, linespacing=1.25, zorder=4)
    ax.text(x, card_y + 0.30, examples, ha="center", va="center", fontsize=7.1,
            color=TEXT_SECONDARY, linespacing=1.3, zorder=4)
    # connector: card bottom -> marker on the track
    ax.plot([x, x], [card_y, track_y + track_h / 2 + 0.02], color=BORDER,
            lw=1.0, zorder=2, solid_capstyle="round")
    ax.scatter([x], [track_y], s=110, facecolor=tint,
               edgecolor=(*matplotlib.colors.to_rgb(C), 0.85),
               linewidth=1.4, zorder=5)

ax.text(0.55, 2.18, "Plan-first\n(commit early)", ha="left", va="top",
        fontsize=9, fontweight="bold", color=TEXT_PRIMARY)
ax.text(9.45, 2.18, "Exploratory\n(defer, simulate many)", ha="right", va="top",
        fontsize=9, fontweight="bold", color=TEXT_PRIMARY)
ax.text(5.0, 1.62, "Environment uncertainty / action-space size increases →",
        ha="center", va="top", fontsize=8.6, color=TEXT_SECONDARY, style="italic")

ax.set_xlim(0, 10)
ax.set_ylim(1.15, 4.15)
ax.set_xticks([])
ax.set_yticks([])
for s in ax.spines.values():
    s.set_visible(False)
fig.tight_layout()
save_figure(fig, "figure3_planning_spectrum.png")
plt.close(fig)

# =====================================================================
# Figure 4: memory three-tier hierarchy (Sec 4)
# =====================================================================
fig, ax = plt.subplots(figsize=(8.6, 4.7), dpi=300)
C = COLOR["memory"]

tiers = [
    ("Context", "In the live prompt", "Cognitive Workspace;\nContext-Folding; ACON",
     0.92, 0.30),
    ("External store", "Retrieved on demand", "MemGPT; A-MEM;\nWebCoach",
     0.55, 0.65),
    ("Weights", "Compiled via training", "MemPO; skill-bank\nco-evolution (COSPLAY)",
     0.15, 0.95),
]
tints4 = sequential_tints(C, len(tiers), light=0.90, dark=0.40)
bar_left, bar_w = 1.3, 6.6
for i, ((name, desc, examples, fidelity, persistence), tint) in enumerate(zip(tiers, tints4)):
    y = 3.15 - i * 1.38
    box = FancyBboxPatch((bar_left, y), bar_w, 1.08,
                          boxstyle="round,pad=0.006,rounding_size=0.03",
                          linewidth=1.1, facecolor=tint,
                          edgecolor=(*matplotlib.colors.to_rgb(C), 0.55), zorder=2)
    ax.add_patch(box)
    ax.text(bar_left + 0.26, y + 0.80, name, fontsize=10.5, fontweight="bold",
            color=TEXT_PRIMARY, va="center", zorder=3)
    ax.text(bar_left + 0.26, y + 0.47, desc, fontsize=8.3, color=TEXT_SECONDARY,
            va="center", style="italic", zorder=3)
    ax.text(bar_left + 0.26, y + 0.15, examples, fontsize=7.6, color=TEXT_SECONDARY,
            va="center", linespacing=1.3, zorder=3)
    # fidelity/persistence mini-bars, rounded ends
    for k, (val, lab, ylab) in enumerate([(fidelity, "Fidelity", 0.65),
                                           (persistence, "Persistence", 0.30)]):
        bx = bar_left + bar_w - 2.05
        by = y + ylab
        ax.text(bx - 0.10, by, lab, fontsize=6.8, color=TEXT_SECONDARY,
                ha="right", va="center", zorder=3)
        track = FancyBboxPatch((bx, by - 0.06), 1.55, 0.12,
                                boxstyle="round,pad=0,rounding_size=0.06",
                                facecolor="white", edgecolor=BORDER,
                                linewidth=0.8, zorder=3)
        ax.add_patch(track)
        if val > 0.02:
            fill = FancyBboxPatch((bx, by - 0.06), 1.55 * val, 0.12,
                                   boxstyle="round,pad=0,rounding_size=0.06",
                                   facecolor=TEXT_PRIMARY, edgecolor="none", zorder=4)
            ax.add_patch(fill)

ax.annotate("", xy=(bar_left - 0.18, 0.20), xytext=(bar_left - 0.18, 3.95),
            arrowprops=dict(arrowstyle="-|>", color=BORDER, lw=1.2))
ax.text(bar_left - 0.38, 2.05, "Persistence & durability increase",
        rotation=90, ha="center", va="center", fontsize=8.2, color=TEXT_SECONDARY,
        style="italic")

ax.set_xlim(0, 8.3)
ax.set_ylim(0, 4.4)
ax.set_xticks([])
ax.set_yticks([])
for s in ax.spines.values():
    s.set_visible(False)
fig.tight_layout()
save_figure(fig, "figure4_memory_hierarchy.png")
plt.close(fig)

print("done")
