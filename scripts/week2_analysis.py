"""Week 2 - Statistical analysis & trend identification on the cleaned Indian rainfall data.

Usage:  python scripts/week2_analysis.py data/rainfall_cleaned.csv week2

Writes into <out_dir>:
  week2_statistical_outputs.xlsx   raw statistical outputs (one sheet per analysis)
  charts/fig1..fig6 .png           charts used in the report
  results.json                     headline numbers quoted in the report
Only numpy, pandas, scipy, matplotlib and openpyxl are needed.
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

BLUE, ORANGE, GREY, INK = "#257de0", "#f47230", "#9aa5b1", "#1f2933"
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
SEASONS = ["jan_feb", "mar_may", "jun_sep", "oct_dec"]
ALPHA = 0.05

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": "#c5ccd3",
    "axes.labelcolor": INK, "text.color": INK, "xtick.color": INK, "ytick.color": INK,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": "#e8ecf0", "grid.linewidth": 0.6, "axes.axisbelow": True,
    "figure.dpi": 150, "savefig.bbox": "tight",
})


def bh_adjust(p):
    """Benjamini-Hochberg FDR adjusted p-values."""
    p = np.asarray(p, float)
    order = np.argsort(p)
    ranked = p[order] * len(p) / (np.arange(len(p)) + 1)
    ranked = np.minimum.accumulate(ranked[::-1])[::-1]
    out = np.empty_like(p)
    out[order] = np.minimum(ranked, 1)
    return out


def describe(s):
    s = s.dropna()
    q1, q3 = s.quantile([.25, .75])
    return {
        "n": len(s), "mean": s.mean(), "median": s.median(), "mode_bin(50mm)": (s // 50 * 50).mode().iloc[0],
        "std": s.std(), "variance": s.var(), "min": s.min(), "q1": q1, "q3": q3, "max": s.max(),
        "range": s.max() - s.min(), "iqr": q3 - q1, "cv_pct": s.std() / s.mean() * 100 if s.mean() else np.nan,
        "skewness": stats.skew(s), "excess_kurtosis": stats.kurtosis(s),
    }


def main(csv, out):
    out = Path(out)
    (out / "charts").mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(csv)
    R = {}  # headline results
    sheets = {}

    # ---------------------------------------------------------------- 1. descriptive
    cols = MONTHS + SEASONS + ["annual", "monsoon_share_pct"]
    desc = pd.DataFrame({c: describe(df[c]) for c in cols}).T.round(2)
    desc.index.name = "variable"
    sheets["1_Descriptive_All"] = desc.reset_index()

    by_sd = df.groupby("subdivision")["annual"].apply(lambda s: pd.Series(describe(s))).unstack().round(2)
    by_sd = by_sd.sort_values("mean", ascending=False)
    by_sd["monsoon_share_mean_pct"] = df.groupby("subdivision")["monsoon_share_pct"].mean().round(1)
    sheets["2_Annual_By_Subdivision"] = by_sd.reset_index()
    R["annual_mean"] = round(df.annual.mean(), 1)
    R["annual_median"] = round(df.annual.median(), 1)
    R["annual_std"] = round(df.annual.std(), 1)
    R["annual_skew"] = round(stats.skew(df.annual), 2)
    R["annual_skew_log"] = round(stats.skew(np.log1p(df.annual)), 2)
    R["annual_cv"] = round(df.annual.std() / df.annual.mean() * 100, 1)
    R["most_variable"] = by_sd.sort_values("cv_pct", ascending=False).head(3)[["cv_pct"]].round(1).reset_index().values.tolist()
    R["least_variable"] = by_sd.sort_values("cv_pct").head(3)[["cv_pct"]].round(1).reset_index().values.tolist()

    # ---------------------------------------------------------------- 2. distribution tests
    rows = []
    for name, s in [("annual (all rows)", df.annual), ("log(annual)", np.log1p(df.annual)),
                    ("jun_sep (all rows)", df.jun_sep), ("monsoon_share_pct", df.monsoon_share_pct)]:
        k2, p = stats.normaltest(s)
        rows.append({"variable": name, "n": len(s), "skewness": round(stats.skew(s), 2),
                     "excess_kurtosis": round(stats.kurtosis(s), 2), "dagostino_K2": round(k2, 1),
                     "p_value": p, "normal_at_5pct": "Yes" if p > ALPHA else "No"})
    sheets["3_Normality"] = pd.DataFrame(rows)

    # national yearly series = simple mean across sub-divisions reporting that year
    nat = df.groupby("year")[["annual", "jun_sep", "oct_dec", "jan_feb", "mar_may"]].mean().round(2)
    nat["n_subdivisions"] = df.groupby("year").size()
    nat["z_annual"] = ((nat.annual - nat.annual.mean()) / nat.annual.std()).round(2)
    nat["pct_dev_from_mean"] = ((nat.annual / nat.annual.mean() - 1) * 100).round(1)
    nat["rolling_11yr"] = nat.annual.rolling(11, center=True).mean().round(1)
    nat["flag"] = np.where(nat.z_annual <= -1, "dry (z<=-1)", np.where(nat.z_annual >= 1, "wet (z>=1)", ""))
    sheets["8_National_Series"] = nat.reset_index()
    R["nat_mean"] = round(nat.annual.mean(), 1)
    R["nat_std"] = round(nat.annual.std(), 1)
    sw = stats.shapiro(nat.annual)
    R["nat_shapiro_p"] = round(sw.pvalue, 3)

    # ---------------------------------------------------------------- 3. trend tests
    yrs = nat.index.values
    tau, p_tau = stats.kendalltau(yrs, nat.annual)
    sen = stats.theilslopes(nat.annual, yrs)
    ols = stats.linregress(yrs, nat.annual)
    tr = [{"series": "National mean annual", "n_years": len(yrs), "kendall_tau": round(tau, 3), "mk_p_value": p_tau,
           "sen_slope_mm_per_decade": round(sen[0] * 10, 2), "ols_slope_mm_per_decade": round(ols.slope * 10, 2),
           "ols_p_value": ols.pvalue, "ols_r2": round(ols.rvalue ** 2, 3)}]
    for c, label in [("jun_sep", "National mean Jun-Sep"), ("oct_dec", "National mean Oct-Dec"),
                     ("jan_feb", "National mean Jan-Feb"), ("mar_may", "National mean Mar-May")]:
        t, p = stats.kendalltau(yrs, nat[c]); s = stats.theilslopes(nat[c], yrs); o = stats.linregress(yrs, nat[c])
        tr.append({"series": label, "n_years": len(yrs), "kendall_tau": round(t, 3), "mk_p_value": p,
                   "sen_slope_mm_per_decade": round(s[0] * 10, 2), "ols_slope_mm_per_decade": round(o.slope * 10, 2),
                   "ols_p_value": o.pvalue, "ols_r2": round(o.rvalue ** 2, 3)})
    sheets["4_National_Trend"] = pd.DataFrame(tr)
    R["nat_trend"] = {"tau": round(tau, 3), "p": round(p_tau, 3), "sen_per_decade": round(sen[0] * 10, 2),
                      "ols_per_decade": round(ols.slope * 10, 2), "r2": round(ols.rvalue ** 2, 3), "ols_p": round(ols.pvalue, 3)}
    R["season_trends"] = {r["series"]: [r["sen_slope_mm_per_decade"], round(r["mk_p_value"], 3)] for r in tr[1:]}

    # robustness: drop the 22 rows touched by imputation
    clean_only = df[df.fixed_fields.isna()]
    n2 = clean_only.groupby("year").annual.mean()
    s2 = stats.theilslopes(n2.values, n2.index.values); t2, p2 = stats.kendalltau(n2.index.values, n2.values)
    R["trend_without_imputed"] = {"sen_per_decade": round(s2[0] * 10, 2), "p": round(p2, 3)}

    # data-quality check on the strongest trend: Arunachal Pradesh shows an abrupt level shift
    ap = df[df.subdivision == "Arunachal Pradesh"].set_index("year").annual.sort_index()
    jump = ap.diff().abs().idxmax()
    a_pre, a_post = ap[ap.index < jump], ap[ap.index >= jump]
    wa = stats.ttest_ind(a_pre, a_post, equal_var=False)
    R["arunachal_break"] = {"year": int(jump), "mean_before": round(a_pre.mean(), 0), "mean_after": round(a_post.mean(), 0),
                            "sd_before": round(a_pre.std(), 0), "sd_after": round(a_post.std(), 0), "welch_p": float(wa.pvalue),
                            "n_before": len(a_pre), "n_after": len(a_post)}
    ex = df[df.subdivision != "Arunachal Pradesh"].groupby("year").annual.mean()
    s3 = stats.theilslopes(ex.values, ex.index.values); t3, p3 = stats.kendalltau(ex.index.values, ex.values)
    R["trend_without_arunachal"] = {"sen_per_decade": round(s3[0] * 10, 2), "p": round(p3, 3)}
    sheets["5b_Arunachal_Check"] = pd.DataFrame([{**R["arunachal_break"], "note": "Abrupt level shift looks like a station/measurement change, not climate; treat the Arunachal trend with caution."}])

    # per sub-division trends
    rows = []
    for sd, g in df.groupby("subdivision"):
        g = g.sort_values("year")
        t, p = stats.kendalltau(g.year, g.annual)
        s = stats.theilslopes(g.annual, g.year)
        rows.append({"subdivision": sd, "n_years": len(g), "mean_annual_mm": round(g.annual.mean(), 1),
                     "kendall_tau": round(t, 3), "mk_p_value": p, "sen_slope_mm_per_decade": round(s[0] * 10, 1),
                     "change_pct_per_decade": round(s[0] * 10 / g.annual.mean() * 100, 2)})
    sd_tr = pd.DataFrame(rows)
    sd_tr["p_fdr_bh"] = bh_adjust(sd_tr.mk_p_value)
    sd_tr["significant_raw_5pct"] = np.where(sd_tr.mk_p_value < ALPHA, "Yes", "No")
    sd_tr["significant_after_fdr"] = np.where(sd_tr.p_fdr_bh < ALPHA, "Yes", "No")
    sd_tr = sd_tr.sort_values("sen_slope_mm_per_decade").reset_index(drop=True)
    sheets["5_Trend_By_Subdivision"] = sd_tr
    R["n_sig_raw"] = int((sd_tr.mk_p_value < ALPHA).sum())
    R["n_sig_fdr"] = int((sd_tr.p_fdr_bh < ALPHA).sum())
    R["n_decline"] = int((sd_tr.sen_slope_mm_per_decade < 0).sum())
    R["sig_raw_list"] = sd_tr[sd_tr.mk_p_value < ALPHA][["subdivision", "sen_slope_mm_per_decade", "mk_p_value"]].round(4).values.tolist()
    R["sig_fdr_list"] = sd_tr[sd_tr.p_fdr_bh < ALPHA][["subdivision", "sen_slope_mm_per_decade", "p_fdr_bh"]].round(4).values.tolist()

    # ---------------------------------------------------------------- 4. hypothesis tests
    early, late = nat[nat.index <= 1957], nat[nat.index >= 1958]
    tests = []

    def two_group(label, a, b, h0):
        w = stats.ttest_ind(a, b, equal_var=False)
        u = stats.mannwhitneyu(a, b, alternative="two-sided")
        pooled = np.sqrt(((len(a) - 1) * a.var() + (len(b) - 1) * b.var()) / (len(a) + len(b) - 2))
        d = (a.mean() - b.mean()) / pooled
        diff = b.mean() - a.mean()
        se = np.sqrt(a.var() / len(a) + b.var() / len(b))
        dfw = w.df
        ci = stats.t.interval(0.95, dfw, loc=diff, scale=se)
        tests.append({"test": label, "H0": h0, "group_A": f"1901-1957 (n={len(a)}) mean {a.mean():.1f}",
                      "group_B": f"1958-2015 (n={len(b)}) mean {b.mean():.1f}", "diff_B_minus_A": round(diff, 1),
                      "ci95_low": round(ci[0], 1), "ci95_high": round(ci[1], 1), "cohens_d": round(d, 2),
                      "welch_t": round(w.statistic, 2), "welch_p": w.pvalue, "mann_whitney_p": u.pvalue,
                      "reject_H0_5pct": "Yes" if w.pvalue < ALPHA else "No"})
        return tests[-1]

    r1 = two_group("Annual rainfall: early vs late period", early.annual, late.annual, "Mean annual rainfall is the same in both periods")
    r2 = two_group("Monsoon (Jun-Sep): early vs late", early.jun_sep, late.jun_sep, "Mean monsoon rainfall is the same in both periods")
    r3 = two_group("Post-monsoon (Oct-Dec): early vs late", early.oct_dec, late.oct_dec, "Mean Oct-Dec rainfall is the same in both periods")
    lev = stats.levene(early.annual, late.annual)
    tests.append({"test": "Variability: early vs late (Levene)", "H0": "Year-to-year variance is the same in both periods",
                  "group_A": f"SD {early.annual.std():.1f}", "group_B": f"SD {late.annual.std():.1f}",
                  "welch_t": round(lev.statistic, 2), "welch_p": lev.pvalue, "reject_H0_5pct": "Yes" if lev.pvalue < ALPHA else "No"})
    decades = [g.annual.values for _, g in nat.groupby(nat.index // 10 * 10)]
    kw = stats.kruskal(*decades)
    an = stats.f_oneway(*decades)
    tests.append({"test": "Annual rainfall across decades (Kruskal-Wallis)", "H0": "All decades have the same distribution",
                  "welch_t": round(kw.statistic, 2), "welch_p": kw.pvalue, "reject_H0_5pct": "Yes" if kw.pvalue < ALPHA else "No"})
    tests.append({"test": "Annual rainfall across decades (one-way ANOVA)", "H0": "All decade means are equal",
                  "welch_t": round(an.statistic, 2), "welch_p": an.pvalue, "reject_H0_5pct": "Yes" if an.pvalue < ALPHA else "No"})
    sheets["6_Hypothesis_Tests"] = pd.DataFrame(tests)
    R["h_annual"] = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r1.items() if k in ("diff_B_minus_A", "ci95_low", "ci95_high", "cohens_d", "welch_p", "mann_whitney_p")}
    R["h_monsoon"] = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r2.items() if k in ("diff_B_minus_A", "ci95_low", "ci95_high", "cohens_d", "welch_p", "mann_whitney_p")}
    R["h_oct_dec"] = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r3.items() if k in ("diff_B_minus_A", "ci95_low", "ci95_high", "cohens_d", "welch_p", "mann_whitney_p")}
    R["levene_p"] = round(lev.pvalue, 3)
    R["sd_early"], R["sd_late"] = round(early.annual.std(), 1), round(late.annual.std(), 1)
    R["kruskal_p"] = round(kw.pvalue, 4); R["anova_p"] = round(an.pvalue, 4)
    R["early_mean"], R["late_mean"] = round(early.annual.mean(), 1), round(late.annual.mean(), 1)

    # ---------------------------------------------------------------- 5. correlations
    def corr_row(label, x, y):
        r, p = stats.pearsonr(x, y); rs, ps = stats.spearmanr(x, y)
        z = np.arctanh(r); se = 1 / np.sqrt(len(x) - 3)
        lo, hi = np.tanh(z - 1.96 * se), np.tanh(z + 1.96 * se)
        return {"pair": label, "n": len(x), "pearson_r": round(r, 3), "pearson_p": p, "ci95_low": round(lo, 3),
                "ci95_high": round(hi, 3), "spearman_rho": round(rs, 3), "spearman_p": ps}

    c = []
    c.append(corr_row("Jun-Sep vs Annual (all sub-division-years)", df.jun_sep, df.annual))
    c.append(corr_row("Monsoon share % vs Annual (all sub-division-years)", df.monsoon_share_pct, df.annual))
    c.append(corr_row("Jan-Feb vs Mar-May (all sub-division-years)", df.jan_feb, df.mar_may))
    c.append(corr_row("Jun-Sep vs Oct-Dec (all sub-division-years)", df.jun_sep, df.oct_dec))
    c.append(corr_row("National Jun-Sep vs Oct-Dec (yearly)", nat.jun_sep, nat.oct_dec))
    c.append(corr_row("Year vs National annual", pd.Series(yrs, index=nat.index), nat.annual))
    msd = by_sd.reset_index()
    c.append(corr_row("Mean annual vs CV% (36 sub-divisions)", msd["mean"], msd["cv_pct"]))
    c.append(corr_row("Mean annual vs monsoon share % (36 sub-divisions)", msd["mean"], msd["monsoon_share_mean_pct"]))
    ac1 = nat.annual.autocorr(1)
    c.append({"pair": "National annual lag-1 autocorrelation", "n": len(nat) - 1, "pearson_r": round(ac1, 3)})
    sheets["7_Correlations"] = pd.DataFrame(c)
    R["corr"] = {r["pair"]: [r["pearson_r"], r.get("spearman_rho"), r.get("pearson_p")] for r in c}
    R["corr_mean_cv_spearman_p"] = float(c[6]["spearman_p"])
    R["corr_mean_cv_ci"] = [c[6]["ci95_low"], c[6]["ci95_high"]]
    corr_m = df[MONTHS + ["annual"]].corr().round(2)
    sheets["7b_Corr_Matrix_Months"] = corr_m.reset_index().rename(columns={"index": "variable"})
    R["month_pair_max"] = None
    cm = corr_m.loc[MONTHS, MONTHS].where(~np.eye(12, dtype=bool)).stack()
    R["month_corr_max"] = [list(cm.idxmax()), round(cm.max(), 2)]
    R["month_corr_min"] = [list(cm.idxmin()), round(cm.min(), 2)]
    R["ann_vs_month"] = corr_m.loc[MONTHS, "annual"].round(2).to_dict()

    # ---------------------------------------------------------------- 6. anomalies
    drought = nat[nat.z_annual <= -1].sort_values("z_annual")
    wet = nat[nat.z_annual >= 1].sort_values("z_annual", ascending=False)
    R["dry_years"] = [[int(y), float(v), float(z)] for y, v, z in zip(drought.index, drought.annual, drought.z_annual)][:8]
    R["wet_years"] = [[int(y), float(v), float(z)] for y, v, z in zip(wet.index, wet.annual, wet.z_annual)][:8]
    R["n_dry"], R["n_wet"] = len(drought), len(wet)
    R["dry_by_period"] = {"1901-1957": int((drought.index <= 1957).sum()), "1958-2015": int((drought.index >= 1958).sum())}
    # dry runs: is the number of dry years in late period different? chi-square would be small-n -> fisher
    tab = [[int((drought.index <= 1957).sum()), len(early) - int((drought.index <= 1957).sum())],
           [int((drought.index >= 1958).sum()), len(late) - int((drought.index >= 1958).sum())]]
    R["fisher_dry_p"] = round(stats.fisher_exact(tab)[1], 3)
    R["extreme_nat_z"] = [int(nat.z_annual.abs().idxmax()), float(nat.z_annual.loc[nat.z_annual.abs().idxmax()])]
    sheets["9_National_Dry_Wet_Years"] = pd.concat([drought.assign(type="dry"), wet.assign(type="wet")]).reset_index()[
        ["year", "type", "annual", "z_annual", "pct_dev_from_mean", "n_subdivisions"]]

    g = df.groupby("subdivision")["annual"]
    df["z_in_subdivision"] = ((df.annual - g.transform("mean")) / g.transform("std")).round(2)
    q1, q3 = g.transform(lambda s: s.quantile(.25)), g.transform(lambda s: s.quantile(.75))
    iqr = q3 - q1
    df["iqr_outlier"] = (df.annual < q1 - 1.5 * iqr) | (df.annual > q3 + 1.5 * iqr)
    out_counts = df.groupby("subdivision").iqr_outlier.sum().sort_values(ascending=False)
    R["iqr_outliers_total"] = int(df.iqr_outlier.sum())
    R["iqr_outliers_pct"] = round(df.iqr_outlier.mean() * 100, 1)
    R["iqr_outliers_top"] = out_counts.head(3).to_dict()
    top = df.reindex(df.z_in_subdivision.abs().sort_values(ascending=False).index).head(15)
    top = top[["subdivision", "year", "annual", "z_in_subdivision", "iqr_outlier", "fixed_fields"]]
    sheets["10_Extreme_SubdivYears"] = top.reset_index(drop=True)
    R["top_extremes"] = top.head(5)[["subdivision", "year", "annual", "z_in_subdivision"]].values.tolist()
    R["extremes_imputed"] = int(top.fixed_fields.notna().sum())
    oc = out_counts.reset_index(); oc.columns = ["subdivision", "iqr_outlier_years"]
    sheets["10b_IQR_Outlier_Counts"] = oc

    # ---------------------------------------------------------------- charts
    ch = out / "charts"

    # fig1 distribution
    fig, ax = plt.subplots(1, 2, figsize=(9.2, 3.3))
    ax[0].hist(df.annual, bins=45, color=BLUE, edgecolor="white", linewidth=.4)
    ax[0].axvline(df.annual.mean(), color=ORANGE, lw=1.6); ax[0].axvline(df.annual.median(), color=INK, lw=1.2, ls="--")
    ax[0].set_ylim(0, 570)
    ax[0].text(df.annual.mean() + 50, 525, f"mean {df.annual.mean():,.0f}", color=ORANGE, fontsize=8.5)
    ax[0].text(df.annual.median() - 50, 525, f"median {df.annual.median():,.0f}", color=INK, fontsize=8.5, ha="right")
    ax[0].set_title("Annual rainfall is right-skewed", loc="left", fontsize=10.5, fontweight="bold")
    ax[0].set_xlabel("Annual rainfall (mm)"); ax[0].set_ylabel("Sub-division-years")
    ax[1].hist(np.log1p(df.annual), bins=45, color=BLUE, edgecolor="white", linewidth=.4)
    ax[1].set_title("Log scale tames the skew and reveals two regimes", loc="left", fontsize=10.5, fontweight="bold")
    ax[1].set_xlabel("log(1 + annual rainfall)")
    fig.tight_layout(); fig.savefig(ch / "fig1_distribution.png"); plt.close(fig)

    # fig2 monthly boxplots
    fig, ax = plt.subplots(figsize=(9.2, 3.5))
    bp = ax.boxplot([df[m] for m in MONTHS], tick_labels=[m.capitalize() for m in MONTHS], patch_artist=True, widths=.6,
                    flierprops=dict(marker="o", markersize=2, markerfacecolor=GREY, markeredgecolor="none", alpha=.6),
                    medianprops=dict(color=ORANGE, lw=1.6), whiskerprops=dict(color=GREY), capprops=dict(color=GREY))
    for b in bp["boxes"]:
        b.set(facecolor="#cfe3fb", edgecolor=BLUE, linewidth=.9)
    ax.set_ylabel("Monthly rainfall (mm)")
    ax.set_title("Spread explodes in the monsoon months (Jun-Sep); dots are outlier sub-division-years", loc="left", fontsize=10.5, fontweight="bold")
    fig.tight_layout(); fig.savefig(ch / "fig2_monthly_boxplots.png"); plt.close(fig)

    # fig3 national series, trend, dry/wet
    fig, ax = plt.subplots(figsize=(9.2, 3.6))
    ax.plot(nat.index, nat.annual, color=BLUE, lw=1, alpha=.8)
    ax.plot(nat.index, nat.rolling_11yr, color=INK, lw=2, label="11-year rolling mean")
    ax.plot(nat.index, ols.intercept + ols.slope * nat.index, color=ORANGE, lw=1.6, ls="--", label=f"linear trend ({ols.slope * 10:+.1f} mm/decade, p={ols.pvalue:.2f})")
    ax.axhline(nat.annual.mean() - nat.annual.std(), color=GREY, lw=.8, ls=":")
    ax.axhline(nat.annual.mean() + nat.annual.std(), color=GREY, lw=.8, ls=":")
    ax.scatter(drought.index, drought.annual, color=ORANGE, s=22, zorder=3, label="dry year (z ≤ −1)")
    ax.scatter(wet.index, wet.annual, color=BLUE, s=22, zorder=3, edgecolor="white", linewidth=.6, label="wet year (z ≥ +1)")
    for y in [1972, 2002, 2009, 1961]:
        ax.annotate(str(y), (y, nat.annual.loc[y]), xytext=(0, -11 if y != 1961 else 7), textcoords="offset points", ha="center", fontsize=8)
    ax.set_ylabel("Mean annual rainfall (mm)"); ax.set_ylim(1050, 1800)
    ax.set_title("No significant long-term trend; the series bounces around its mean", loc="left", fontsize=10.5, fontweight="bold")
    ax.legend(loc="upper center", bbox_to_anchor=(.5, -.12), fontsize=8, frameon=False, ncol=4)
    fig.tight_layout(); fig.savefig(ch / "fig3_national_trend.png"); plt.close(fig)

    # fig4 mean vs CV
    fig, ax = plt.subplots(figsize=(6.4, 4.0))
    ax.scatter(msd["mean"], msd["cv_pct"], color=BLUE, s=34, edgecolor="white", linewidth=.6)
    b = np.polyfit(np.log(msd["mean"]), msd["cv_pct"], 1)
    xs = np.linspace(msd["mean"].min(), msd["mean"].max(), 100)
    ax.plot(xs, b[0] * np.log(xs) + b[1], color=ORANGE, lw=1.5, ls="--")
    lab = {"West Rajasthan": (6, 2), "Saurashtra & Kutch": (6, 2), "Arunachal Pradesh": (-6, 7), "Coastal Karnataka": (-6, 8),
           "Tamil Nadu": (6, -10), "Gujarat Region": (6, -9), "Lakshadweep": (6, 2), "Konkan & Goa": (-6, 6)}
    for _, r in msd.iterrows():
        if r["subdivision"] in lab:
            dx, dy = lab[r["subdivision"]]
            ax.annotate(r["subdivision"], (r["mean"], r["cv_pct"]), xytext=(dx, dy), textcoords="offset points",
                        ha="left" if dx > 0 else "right", fontsize=7.5)
    rho = stats.spearmanr(msd["mean"], msd["cv_pct"])
    ax.set_xlabel("Mean annual rainfall (mm)"); ax.set_ylabel("Year-to-year variability (CV %)")
    ax.set_title(f"Drier regions are far less reliable (Spearman ρ = {rho.statistic:.2f})", loc="left", fontsize=10.5, fontweight="bold")
    fig.tight_layout(); fig.savefig(ch / "fig4_mean_vs_cv.png"); plt.close(fig)

    # fig5 correlation heatmap
    fig, ax = plt.subplots(figsize=(6.6, 5.4))
    mat = corr_m.values
    im = ax.imshow(mat, cmap="Blues", vmin=0, vmax=1)
    labs = [m.capitalize() for m in MONTHS] + ["Annual"]
    ax.set_xticks(range(13)); ax.set_xticklabels(labs, rotation=45, ha="right", fontsize=8)
    ax.set_yticks(range(13)); ax.set_yticklabels(labs, fontsize=8); ax.grid(False)
    for i in range(13):
        for j in range(13):
            ax.text(j, i, f"{mat[i, j]:.2f}".lstrip("0") if mat[i, j] < 1 else "1", ha="center", va="center", fontsize=6.3,
                    color="white" if mat[i, j] > .6 else INK)
    ax.set_title("Which months move together? Jun–Sep track the annual total (r = .72–.89)", loc="left", fontsize=10.5, fontweight="bold")
    cb = fig.colorbar(im, ax=ax, shrink=.78); cb.set_label("Pearson r", fontsize=8)
    fig.tight_layout(); fig.savefig(ch / "fig5_correlation_heatmap.png"); plt.close(fig)

    # fig6 trend per sub-division
    t = sd_tr.copy()
    colors = [ORANGE if f == "Yes" else (BLUE if v > 0 else GREY) for f, v in zip(t.significant_raw_5pct, t.sen_slope_mm_per_decade)]
    fig, ax = plt.subplots(figsize=(7.2, 6.4))
    ax.barh(t.subdivision, t.sen_slope_mm_per_decade, color=[ORANGE if f == "Yes" else "#a9c9ee" for f in t.significant_raw_5pct], height=.68)
    ax.axvline(0, color=INK, lw=.8)
    ax.set_xlabel("Sen's slope of annual rainfall (mm per decade)")
    ax.tick_params(axis="y", labelsize=7.5)
    ax.set_title("Trend by sub-division (orange = significant at 5%, raw p)", loc="left", fontsize=10.5, fontweight="bold")
    ax.text(-120, 0, "step change in 1965 (data-quality note)", fontsize=8, color="white", va="center", ha="center")
    ax.grid(axis="y", visible=False)
    fig.tight_layout(); fig.savefig(ch / "fig6_trend_by_subdivision.png"); plt.close(fig)

    # ---------------------------------------------------------------- method notes + write
    notes = pd.DataFrame({"step": [
        "Data", "Descriptive", "Distribution", "National series", "Trend", "Two-period test", "Decades", "Correlation",
        "Multiple testing", "Anomalies", "Robustness", "Limitation"], "what_and_why": [
        "data/rainfall_cleaned.csv from Week 1: 4,112 sub-division-years, 36 sub-divisions, 1901-2015.",
        "Mean, median, SD, CV, quartiles, skewness, kurtosis. Median and IQR are quoted next to the mean because rainfall is skewed.",
        "D'Agostino-Pearson normality test + skewness. Rejects normality for raw rainfall, so rank-based tests are run next to t-tests.",
        "Simple mean of all sub-divisions reporting in a year (34-36 per year). Not area-weighted.",
        "Mann-Kendall (Kendall tau vs year) for significance and Theil-Sen slope for size: both are robust to skew and outliers. OLS shown for comparison.",
        "Welch t-test (unequal variances) + Mann-Whitney U, with 95% CI and Cohen's d. Split 1901-1957 vs 1958-2015 gives near-equal groups.",
        "Kruskal-Wallis (and ANOVA for comparison) on the 115 national yearly values grouped by decade.",
        "Pearson r with Fisher-z 95% CI, and Spearman rho as a rank-based check. Correlation is not causation.",
        "36 sub-division trend tests: Benjamini-Hochberg false-discovery-rate adjustment reported alongside raw p-values.",
        "Dry/wet years: national z-score beyond +/-1 SD. Sub-division outliers: 1.5 x IQR rule within each sub-division; extreme z-scores listed.",
        "Trend re-run after removing the 22 rows that had imputed values in Week 1.",
        "Sub-division values are treated as independent although neighbours are correlated; p-values are therefore somewhat optimistic."]})
    sheets["0_Method_Notes"] = notes
    order = sorted(sheets, key=lambda k: (int(''.join(ch_ for ch_ in k.split('_')[0] if ch_.isdigit())), k))
    xlsx = out / "week2_statistical_outputs.xlsx"
    with pd.ExcelWriter(xlsx, engine="openpyxl") as xw:
        for name in order:
            sheets[name].to_excel(xw, sheet_name=name[:31], index=False)
            ws = xw.sheets[name[:31]]
            from openpyxl.styles import Font, PatternFill, Alignment
            for cell in ws[1]:
                cell.font = Font(bold=True, color="FFFFFF"); cell.fill = PatternFill("solid", fgColor="257DE0")
                cell.alignment = Alignment(wrap_text=True, vertical="center")
            ws.freeze_panes = "A2"
            for col in ws.columns:
                w = max(len(str(c.value)) if c.value is not None else 0 for c in col[:60])
                ws.column_dimensions[col[0].column_letter].width = min(max(10, w + 2), 70)
            for row in ws.iter_rows(min_row=2):
                for c in row:
                    if isinstance(c.value, float) and 0 < abs(c.value) < 0.0001:
                        c.number_format = "0.00E+00"
    df.to_csv(out / "rainfall_with_anomaly_flags.csv", index=False)

    def clean(o):
        if isinstance(o, dict): return {str(k): clean(v) for k, v in o.items()}
        if isinstance(o, (list, tuple)): return [clean(v) for v in o]
        if isinstance(o, (np.integer,)): return int(o)
        if isinstance(o, (np.floating,)): return float(o)
        return o
    (out / "results.json").write_text(json.dumps(clean(R), indent=1))
    print("done ->", out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data/rainfall_cleaned.csv", sys.argv[2] if len(sys.argv) > 2 else "week2")
