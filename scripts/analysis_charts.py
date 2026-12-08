"""
analysis_charts.py - answers the 5 questions from the report using the CLEANED data.
Usage : python scripts/analysis_charts.py data/rainfall_cleaned.csv assets
Output: 4 PNG charts in assets/ and assets/insights.json (every number quoted in the README comes from here).

Note: "India-wide" figures are the simple average across sub-divisions (not area-weighted).
"""
import json
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

src, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
df = pd.read_csv(src)
MON = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]

# ---- design tokens (single blue hue for magnitude, one orange accent for emphasis, recessive grid)
INK, MUTED, GRID, BLUE, BLUE_LT, ACCENT = "#191919", "#666666", "#E6E8EE", "#257de0", "#A9CBF2", "#f47230"
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.edgecolor": GRID, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": MUTED, "text.color": INK, "axes.spines.top": False,
                     "axes.spines.right": False, "figure.facecolor": "white", "axes.facecolor": "white"})


def title(ax, head, sub):
    ax.set_title(head, loc="left", fontsize=13, fontweight="bold", pad=30)
    ax.text(0, 1.03, sub, transform=ax.transAxes, fontsize=9, color=MUTED, va="bottom")


# ---------------------------------------------------------------- Q1 average annual rainfall by sub-division
avg = df.groupby("subdivision")["annual"].mean().sort_values()
fig, ax = plt.subplots(figsize=(9, 8))
colors = [ACCENT if i < 3 or i >= len(avg) - 3 else BLUE for i in range(len(avg))]
ax.barh(avg.index, avg.values, color=colors, height=0.62)
for i, (n, v) in enumerate(avg.items()):
    if i < 3 or i >= len(avg) - 3:
        ax.text(v + 25, i, f"{v:,.0f} mm", va="center", fontsize=8.5, color=INK)
ax.xaxis.grid(True, color=GRID, lw=0.8); ax.set_axisbelow(True)
ax.set_xlabel("Average annual rainfall, 1901-2015 (mm)"); ax.tick_params(axis="y", labelsize=8.5, length=0)
ax.spines["left"].set_visible(False)
title(ax, "Q1  Rainfall differs more than 10x between sub-divisions", "Average annual rainfall by IMD sub-division (orange = 3 wettest and 3 driest)")
fig.savefig(out / "q1_annual_by_subdivision.png", dpi=170, bbox_inches="tight"); plt.close(fig)

# ---------------------------------------------------------------- Q2 monsoon share
g = df.groupby("subdivision")[["jun_sep", "annual"]].sum()
share = (g["jun_sep"] / g["annual"] * 100).sort_values()
fig, ax = plt.subplots(figsize=(9, 8))
colors = [ACCENT if i < 3 or i >= len(share) - 3 else BLUE for i in range(len(share))]
ax.barh(share.index, share.values, color=colors, height=0.62)
for i, (n, v) in enumerate(share.items()):
    if i < 3 or i >= len(share) - 3:
        ax.text(v + 1, i, f"{v:.0f}%", va="center", fontsize=8.5)
ax.axvline(100 * g["jun_sep"].sum() / g["annual"].sum(), color=MUTED, lw=1, ls=(0, (4, 3)))
ax.text(100 * g["jun_sep"].sum() / g["annual"].sum() + 0.8, 0.2, "all-India", fontsize=8, color=MUTED)
ax.xaxis.grid(True, color=GRID, lw=0.8); ax.set_axisbelow(True)
ax.set_xlim(0, 100); ax.set_xlabel("Share of annual rainfall that falls in June-September (%)")
ax.tick_params(axis="y", labelsize=8.5, length=0); ax.spines["left"].set_visible(False)
title(ax, "Q2  The monsoon brings 75% of India's rain; Tamil Nadu and J&K are the exceptions", "Share of annual rainfall in Jun-Sep by sub-division (orange = 3 lowest and 3 highest)")
fig.savefig(out / "q2_monsoon_share.png", dpi=170, bbox_inches="tight"); plt.close(fig)

# ---------------------------------------------------------------- Q3/Q4 India-wide yearly mean and decades
yr = df.groupby("year")["annual"].mean()
dec = df.assign(d=(df["year"] // 10 * 10)).groupby("d")["annual"].mean()
fig, ax = plt.subplots(figsize=(10, 4.6))
ax.plot(yr.index, yr.values, color="#B9BEC9", lw=1.2, label="Yearly average")
for d, v in dec.items():
    x0, x1 = max(d, 1901), min(d + 9, 2015)
    ax.hlines(v, x0, x1, color=BLUE, lw=3, capstyle="round")
wet, dry = yr.idxmax(), yr.idxmin()
for yv, lab, col in [(wet, "wettest", ACCENT), (dry, "driest", ACCENT)]:
    ax.plot(yv, yr[yv], "o", ms=8, color=col, markeredgecolor="white", markeredgewidth=2)
    ax.annotate(f"{yv} {lab}: {yr[yv]:,.0f} mm", (yv, yr[yv]), xytext=(10, -3 if lab == "wettest" else 0),
                textcoords="offset points", fontsize=8.5, va="center")
ax.yaxis.grid(True, color=GRID, lw=0.8); ax.set_axisbelow(True); ax.set_ylim(1050, 1800)
ax.set_ylabel("Average annual rainfall (mm)"); ax.set_xlabel("")
ax.legend(handles=[plt.Line2D([], [], color="#B9BEC9", lw=1.5, label="Yearly average"),
                   plt.Line2D([], [], color=BLUE, lw=3, label="Decade average")], frameon=False, loc="lower left", fontsize=8.5)
title(ax, "Q3-Q4  Big year-to-year swings; decade averages stay between 1,300 and 1,480 mm", "Simple average across sub-divisions (not area-weighted). 1900s = 1901-09, 2010s = 2010-15")
fig.savefig(out / "q3_q4_national_trend.png", dpi=170, bbox_inches="tight"); plt.close(fig)

# ---------------------------------------------------------------- Q5 month x sub-division heatmap
hm = df.groupby("subdivision")[MON].mean()
hm = hm.loc[hm.sum(axis=1).sort_values(ascending=False).index]
from matplotlib.colors import LinearSegmentedColormap
cmap = LinearSegmentedColormap.from_list("blue1", ["#F2F7FD", BLUE_LT, "#257de0", "#0B3A78"])
fig, ax = plt.subplots(figsize=(9, 9))
im = ax.imshow(hm.values, aspect="auto", cmap=cmap, vmin=0, vmax=np.percentile(hm.values, 99))
ax.set_xticks(range(12)); ax.set_xticklabels([m.title() for m in MON], fontsize=8.5)
ax.set_yticks(range(len(hm))); ax.set_yticklabels(hm.index, fontsize=8)
ax.tick_params(length=0); [s.set_visible(False) for s in ax.spines.values()]
for i, r in enumerate(hm.values):                      # mark each row's wettest month
    ax.plot(int(np.argmax(r)), i, "o", ms=3.2, color="white" if r.max() > 0.45 * hm.values.max() else INK)
cb = fig.colorbar(im, ax=ax, fraction=0.03, pad=0.02); cb.outline.set_visible(False)
cb.set_label("Average monthly rainfall (mm)", color=MUTED, fontsize=9)
title(ax, "Q5  When it rains: average monthly rainfall by sub-division", "Dot = wettest month in each sub-division; rows sorted by annual total")
fig.savefig(out / "q5_monthly_heatmap.png", dpi=170, bbox_inches="tight"); plt.close(fig)

# ---------------------------------------------------------------- numbers quoted in the README
wettest_month = hm.idxmax(axis=1) if False else hm.apply(lambda r: r.idxmax(), axis=1)
winter = (df.groupby("subdivision")["jan_feb"].mean() / df.groupby("subdivision")["annual"].mean() * 100).sort_values(ascending=False)
ins = {
    "wettest_subdiv": [avg.index[-1], round(avg.iloc[-1])], "driest_subdiv": [avg.index[0], round(avg.iloc[0])],
    "top3": [[n, round(v)] for n, v in avg.iloc[::-1].head(3).items()], "bottom3": [[n, round(v)] for n, v in avg.head(3).items()],
    "ratio": round(avg.iloc[-1] / avg.iloc[0], 1),
    "allindia_monsoon_share": round(100 * g["jun_sep"].sum() / g["annual"].sum(), 1),
    "share_top3": [[n, round(v, 1)] for n, v in share.iloc[::-1].head(3).items()],
    "share_bottom3": [[n, round(v, 1)] for n, v in share.head(3).items()],
    "wettest_year": [int(wet), round(yr[wet])], "driest_year": [int(dry), round(yr[dry])],
    "top5_wet_years": [[int(y), round(v)] for y, v in yr.sort_values(ascending=False).head(5).items()],
    "top5_dry_years": [[int(y), round(v)] for y, v in yr.sort_values().head(5).items()],
    "decades": {f"{int(d)}s": round(v) for d, v in dec.items()},
    "trend_slope_mm_per_decade": round(float(np.polyfit(yr.index, yr.values, 1)[0] * 10), 1),
    "wettest_month_counts": wettest_month.value_counts().to_dict(),
    "winter_share_top3": [[n, round(v, 1)] for n, v in winter.head(3).items()],
    "mean_annual_all": round(float(yr.mean())), "n_rows": int(len(df)), "n_subdiv": int(df["subdivision"].nunique()),
}
(out / "insights.json").write_text(json.dumps(ins, indent=2))
print(json.dumps(ins, indent=1))
