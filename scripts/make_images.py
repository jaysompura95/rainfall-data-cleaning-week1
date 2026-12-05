"""Renders before/after table pictures for the report using real rows from the raw and cleaned files."""
import json
import sys

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

raw_csv, out_dir = sys.argv[1], sys.argv[2]
raw = pd.read_csv(raw_csv, dtype=str, keep_default_na=False)
clean = pd.read_csv(f"{out_dir}/rainfall_cleaned.csv", dtype=str, keep_default_na=False)
S = json.load(open(f"{out_dir}/summary.json"))["samples"]
pairs = S["imputed_1"] + [S["marathwada"], S["odisha"], S["dropped"]]       # 6 rows, same order in both pictures
RAWNAME = {"Marathwada": "MATATHWADA", "Odisha": "ORISSA"}

RC = ["SUBDIVISION", "YEAR", "MAR", "JUL", "OCT", "NOV", "DEC", "ANNUAL", "Jun-Sep"]
CC = ["subdivision", "year", "mar", "jul", "oct", "nov", "dec", "annual", "jun_sep"]


def get(df, namecol, sub, year, upper):
    name = RAWNAME.get(sub, sub.upper()) if upper else sub
    return df[(df[namecol] == name) & (df["YEAR" if upper else "year"] == str(year))].iloc[0]


def draw(rows, cols, title, fname, red, green, amber=frozenset()):
    fig, ax = plt.subplots(figsize=(10, 0.46 * (len(rows) + 1) + 0.5))
    ax.axis("off")
    t = ax.table(cellText=rows, colLabels=cols, loc="center", cellLoc="left")
    t.auto_set_font_size(False); t.set_fontsize(8.5); t.scale(1, 1.55)
    for (r, c), cell in t.get_celld().items():
        cell.set_edgecolor("#D0D5E2")
        if r == 0:
            cell.set_facecolor("#1F2A44"); cell.get_text().set_color("white"); cell.get_text().set_weight("bold")
        elif (r - 1, c) in red:
            cell.set_facecolor("#FBD5D5")
        elif (r - 1, c) in green:
            cell.set_facecolor("#D6F0DC")
        elif (r - 1, c) in amber:
            cell.set_facecolor("#FDEFC8")
    t.auto_set_column_width(list(range(len(cols))))
    ax.set_title(title, loc="left", fontsize=10, fontweight="bold", color="#1F2A44")
    fig.savefig(f"{out_dir}/{fname}", dpi=170, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---------------- BEFORE
before, red, amber = [], set(), set()
for i, (sub, yr) in enumerate(pairs):
    r = get(raw, "SUBDIVISION", sub, yr, True)
    before.append([r[c] for c in RC])
    for j, c in enumerate(RC):
        if r[c] == "NA":
            red.add((i, j))
        elif c == "SUBDIVISION" and (r[c] in ("MATATHWADA", "ORISSA")):
            red.add((i, j))
        elif c == "SUBDIVISION":
            amber.add((i, j))          # ALL CAPS
red_before = red
draw(before, RC, "BEFORE: raw data  (red = text 'NA' / misspelt or outdated name,  yellow = ALL-CAPS name)",
     "before.png", red, set(), amber)

# ---------------- AFTER
after, green = [], set()
for i, (sub, yr) in enumerate(pairs):
    m = clean[(clean["subdivision"] == sub) & (clean["year"] == str(yr))]
    if m.empty:
        rr = get(raw, "SUBDIVISION", sub, yr, True)
        nmiss = sum(rr[c] == "NA" for c in ["JAN","FEB","MAR","APR","MAY","JUN","JUL","AUG","SEP","OCT","NOV","DEC"])
        after.append([sub, str(yr)] + [f"dropped ({nmiss}/12 mo. blank)" if k == 0 else "" for k in range(len(CC) - 2)])
        green.add((i, 2))
        continue
    r = m.iloc[0]
    after.append([r[c] for c in CC])
    ff = r["fixed_fields"]
    for j, c in enumerate(CC):
        monsoon_hit = any(f"{m}(median)" in ff for m in ("jun", "jul", "aug", "sep"))
        if f"{c}(median)" in ff or (c == "annual" and "(median)" in ff) or (c == "jun_sep" and monsoon_hit):
            green.add((i, j))
    if sub in ("Marathwada", "Odisha"):
        green.add((i, 0))
draw(after, CC, "AFTER: cleaned data  (green = fixed: month imputed with median, total recalculated, name corrected, row dropped)",
     "after.png", set(), green)
print("images ok")
