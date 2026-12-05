"""
rain_clean.py  -  Week 1: Find and Clean the Data
Dataset : Rainfall in India 1901-2015 (IMD sub-division monthly rainfall, 4,116 rows x 19 columns)
Usage   : python rain_clean.py <raw_csv> <output_dir>

Every action is written to LOG (column, issue, count, action) -> "Cleaning Log" sheet in the Excel file.
Rule of thumb used for missing numbers:  derive by arithmetic if possible  >  impute (median) if not  >  drop row if mostly empty.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

raw_path, out_dir = Path(sys.argv[1]), Path(sys.argv[2])
out_dir.mkdir(parents=True, exist_ok=True)
LOG = []


def log(column, issue, count, action):
    if int(count) == 0:
        return
    LOG.append({"step": len(LOG) + 1, "column": column, "issue": issue, "count": int(count), "action": action})


MON = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
SEASONS = {"jan_feb": ["jan", "feb"], "mar_may": ["mar", "apr", "may"],
           "jun_sep": ["jun", "jul", "aug", "sep"], "oct_dec": ["oct", "nov", "dec"]}
NUM = MON + ["annual"] + list(SEASONS)

# ------------------------------------------------------------ 1. LOAD as text (nothing is guessed)
raw = pd.read_csv(raw_path, dtype=str, keep_default_na=False)
df = raw.copy()
na_cells_by_col = {c: int((raw[c] == "NA").sum()) for c in raw.columns if (raw[c] == "NA").any()}

# ------------------------------------------------------------ 2. COLUMN NAMES
old = list(df.columns)
df.columns = [c.strip().lower().replace("-", "_") for c in df.columns]
log("Jan-Feb, Mar-May, Jun-Sep, Oct-Dec + all caps headers", "Inconsistent headers: capitals, hyphens (hard to use in formulas/SQL)",
    len(old), "Renamed to lower_snake_case (e.g. Jan-Feb -> jan_feb)")

# ------------------------------------------------------------ 3. TEXT 'NA' -> real blank, then real numbers
n_na = sum(na_cells_by_col.values())
for c in NUM:
    s = df[c].str.strip().replace({"NA": np.nan, "": np.nan})
    num = pd.to_numeric(s, errors="coerce")
    assert (s.notna() == num.notna()).all(), f"unexpected text in {c}"
    df[c] = num
log("jan ... dec, annual, 4 seasonal columns", "Missing values typed as the text 'NA' (makes the whole column text in Excel/Sheets)",
    n_na, "Converted to true blanks; all 17 numeric columns converted to numbers")

# ------------------------------------------------------------ 4. SUBDIVISION names + YEAR
fix = {"MATATHWADA": "Marathwada", "ORISSA": "Odisha"}
for k, v in fix.items():
    log("subdivision", f"Spelling / outdated name '{k.title()}'", (df["subdivision"] == k).sum(), f"Corrected to '{v}'")
df["subdivision"] = df["subdivision"].str.strip().replace(fix)
n_caps = int((df["subdivision"] == df["subdivision"].str.upper()).sum())
df["subdivision"] = df["subdivision"].map(lambda s: s if s in fix.values() else s.title())
log("subdivision", "ALL-CAPS names", n_caps, "Converted to Title Case")
df["year"] = df["year"].astype(int)
log("year", "Stored as text", len(df), "Converted to integer")

# ------------------------------------------------------------ 5. DUPLICATES
n_dup = int(df.duplicated(["subdivision", "year"]).sum())
df = df.drop_duplicates(["subdivision", "year"]).reset_index(drop=True)
log("subdivision + year", "Duplicate sub-division/year rows", n_dup, "Removed")
exact_dups_raw = int(raw.duplicated().sum())

# ------------------------------------------------------------ 6. ROWS THAT ARE MOSTLY EMPTY
miss_months = df[MON].isna().sum(axis=1)
drop = miss_months > 6
dropped_keys = df.loc[drop, ["subdivision", "year"]].astype(str).agg(" ".join, axis=1).tolist()
dropped_pairs = df.loc[drop, ["subdivision", "year"]].values.tolist()
df = df[~drop].reset_index(drop=True)
log("jan ... dec", f"Rows with more than 6 of 12 months missing: {', '.join(dropped_keys)}", drop.sum(),
    "Dropped: filling them would make most of the row invented")

# ------------------------------------------------------------ 7. FIX BLANKS BY ARITHMETIC (exact, no guessing)
df["fixed_fields"] = ""


def flag(mask, text):
    df.loc[mask, "fixed_fields"] += text + ";"


# 7a. a single missing month = season total - the other months of that season
cnt = 0
for s, ms in SEASONS.items():
    for m in ms:
        others = [x for x in ms if x != m]
        mask = df[m].isna() & df[s].notna() & df[others].notna().all(axis=1)
        df.loc[mask, m] = (df.loc[mask, s] - df.loc[mask, others].sum(axis=1)).clip(lower=0).round(1)
        flag(mask, f"{m}(derived)")
        cnt += int(mask.sum())
log("jan ... dec", "Month blank but its seasonal total is known", cnt, "Derived: month = seasonal total - other months")

# 7b. season / annual totals missing but all parts present
cnt = 0
for s, ms in SEASONS.items():
    mask = df[s].isna() & df[ms].notna().all(axis=1)
    df.loc[mask, s] = df.loc[mask, ms].sum(axis=1).round(1)
    flag(mask, f"{s}(derived)")
    cnt += int(mask.sum())
mask = df["annual"].isna() & df[MON].notna().all(axis=1)
df.loc[mask, "annual"] = df.loc[mask, MON].sum(axis=1).round(1)
flag(mask, "annual(derived)")
cnt += int(mask.sum())
log("jan_feb, mar_may, jun_sep, oct_dec, annual", "Total blank although all its months are present", cnt,
    "Derived: total = sum of its months")

# ------------------------------------------------------------ 8. REMAINING BLANK MONTHS -> median of same sub-division & month
imp_rows = pd.Series(False, index=df.index)
cnt = 0
for m in MON:
    mask = df[m].isna()
    med = df.groupby("subdivision")[m].transform("median")
    df.loc[mask, m] = med[mask].round(1)
    flag(mask, f"{m}(median)")
    imp_rows |= mask
    cnt += int(mask.sum())
log("jan ... dec", "Month blank and cannot be derived", cnt,
    "Imputed with the median of that sub-division's same month (rainfall is seasonal, so a month-specific median is safer than a yearly average)")

# totals of any row we touched are recomputed so that months always add up to the totals
for s, ms in SEASONS.items():
    df.loc[imp_rows, s] = df.loc[imp_rows, ms].sum(axis=1).round(1)
df.loc[imp_rows, "annual"] = df.loc[imp_rows, MON].sum(axis=1).round(1)
log("jan_feb, mar_may, jun_sep, oct_dec, annual", "Totals of rows with imputed months would no longer add up", imp_rows.sum(),
    "Recalculated as the sum of months (rows are flagged in fixed_fields)")

# any total still blank (all months known) is the sum of the months
for s, ms in SEASONS.items():
    df[s] = df[s].fillna(df[ms].sum(axis=1).round(1))
df["annual"] = df["annual"].fillna(df[MON].sum(axis=1).round(1))
df["fixed_fields"] = df["fixed_fields"].str.rstrip(";")

# ------------------------------------------------------------ 9. DERIVED COLUMNS (help the 5 questions)
df["decade"] = (df["year"] // 10 * 10).astype(str) + "s"
df["monsoon_share_pct"] = (df["jun_sep"] / df["annual"] * 100).round(1)
log("decade, monsoon_share_pct", "Needed to answer the analysis questions", len(df),
    "Added: decade (e.g. 1950s) and share of annual rainfall that falls in Jun-Sep")

# ------------------------------------------------------------ 10. VALIDATION (script stops if any fails)
tot_dev = (df[MON].sum(axis=1) - df["annual"]).abs().max()
sea_dev = max((df[ms].sum(axis=1) - df[s]).abs().max() for s, ms in SEASONS.items())
checks = {
    "No text 'NA' left; all 17 rainfall columns numeric": all(pd.api.types.is_numeric_dtype(df[c]) for c in NUM),
    "No blank rainfall cells": not df[NUM].isna().any().any(),
    "No negative rainfall": (df[NUM] >= 0).all().all(),
    "year is whole number between 1901 and 2015": df["year"].between(1901, 2015).all(),
    "No duplicate sub-division + year": not df.duplicated(["subdivision", "year"]).any(),
    "36 sub-divisions, no misspelt names": df["subdivision"].nunique() == 36 and not df["subdivision"].isin(["Matathwada", "Orissa"]).any(),
    f"12 months add up to annual (max gap {tot_dev:.2f} mm, limit 1 mm)": tot_dev <= 1.0,
    f"Seasonal totals match their months (max gap {sea_dev:.2f} mm, limit 1 mm)": sea_dev <= 1.0,
    "monsoon_share_pct between 0 and 100": df["monsoon_share_pct"].between(0, 100).all(),
}
for k, v in checks.items():
    print(("PASS  " if v else "FAIL  ") + k)
assert all(checks.values())

# ------------------------------------------------------------ 11. EXPORT
log_df = pd.DataFrame(LOG)
df.to_csv(out_dir / "rainfall_cleaned.csv", index=False)
log_df.to_csv(out_dir / "cleaning_log.csv", index=False)

before_after = pd.DataFrame({
    "metric": ["Rows", "Columns", "Cells holding the text 'NA'", "Rows with any blank rainfall value",
               "Numeric columns stored as text", "Sub-division names in ALL CAPS", "Misspelt / outdated names",
               "Headers in capitals / with hyphens", "Rows where months add up to annual"],
    "before": [len(raw), raw.shape[1], n_na, int((raw[list(raw.columns[2:])] == "NA").any(axis=1).sum()),
               17, int((raw["SUBDIVISION"] == raw["SUBDIVISION"].str.upper()).sum()), int(raw["SUBDIVISION"].isin(fix).sum()),
               len(old), "Not checkable (text 'NA')"],
    "after": [len(df), df.shape[1], 0, 0, 0, 0, 0, 0, f"{len(df)} of {len(df)} (within 1 mm)"],
})
questions = pd.DataFrame({"#": range(1, 6), "question": [
    "Which sub-divisions get the highest and lowest average annual rainfall?",
    "How much of annual rainfall falls in the monsoon (Jun-Sep), and does that share differ between regions?",
    "Which years were the wettest and driest for India as a whole (average of all sub-divisions)?",
    "Is there a long-term trend in annual rainfall: how do decades from the 1900s to the 2010s compare?",
    "Which month is the wettest in each sub-division, and which regions get meaningful winter (Jan-Feb) rain?"]})
dictionary = pd.DataFrame([
    ("subdivision", "IMD meteorological sub-division (36), Title Case"), ("year", "Year (1901-2015)"),
    ("jan ... dec", "Monthly rainfall in millimetres (mm)"), ("annual", "Total rainfall for the year (mm)"),
    ("jan_feb, mar_may, jun_sep, oct_dec", "Seasonal rainfall totals (mm)"),
    ("fixed_fields", "Audit flag: cells derived by arithmetic or imputed (e.g. nov(median))"),
    ("decade", "Derived: decade of the year, e.g. 1950s"),
    ("monsoon_share_pct", "Derived: jun_sep as % of annual")], columns=["column", "meaning"])
with pd.ExcelWriter(out_dir / "rainfall_cleaned.xlsx", engine="openpyxl") as xw:
    df.to_excel(xw, sheet_name="Cleaned Data", index=False)
    log_df.to_excel(xw, sheet_name="Cleaning Log", index=False)
    before_after.to_excel(xw, sheet_name="Before vs After", index=False)
    questions.to_excel(xw, sheet_name="5 Questions", index=False)
    dictionary.to_excel(xw, sheet_name="Data Dictionary", index=False)
    for ws in xw.book.worksheets:
        ws.freeze_panes = "A2"
        for col in ws.columns:
            w = max(len(str(c.value)) if c.value is not None else 0 for c in col[:100])
            ws.column_dimensions[col[0].column_letter].width = min(max(w + 2, 8), 70)

# rows to show in the before/after pictures (real rows from the file)
def pick(mask_fn):
    r = df[mask_fn(df)].iloc[0]
    return [r["subdivision"], int(r["year"])]
samples = {
    "imputed_1": [["Andaman & Nicobar Islands", 1923], ["Andaman & Nicobar Islands", 1924], ["Arunachal Pradesh", 1916]],
    "marathwada": pick(lambda d: d["subdivision"].eq("Marathwada")),
    "odisha": pick(lambda d: d["subdivision"].eq("Odisha")),
    "dropped": dropped_pairs[0],
}
summary = {"rows_raw": len(raw), "cols_raw": raw.shape[1], "rows_clean": len(df), "cols_clean": df.shape[1],
           "na_cells": n_na, "dropped": dropped_keys, "samples": samples, "dropped_pairs": dropped_pairs, "exact_dups_raw": exact_dups_raw,
           "checks": {k: bool(v) for k, v in checks.items()}}
(out_dir / "summary.json").write_text(json.dumps(summary, indent=2))
print(f"Done: {len(raw)} -> {len(df)} rows, {raw.shape[1]} -> {df.shape[1]} columns")
