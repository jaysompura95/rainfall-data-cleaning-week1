<div align="center">

# 🌧️ Rainfall in India, 1901–2015
### From messy IMD export to analysis-ready data: a documented cleaning pipeline

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-data%20cleaning-150458?logo=pandas&logoColor=white)
![Rows](https://img.shields.io/badge/rows-4%2C112-257de0)
![Checks](https://img.shields.io/badge/validation%20checks-9%2F9%20passing-2ea44f)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

**Week 1 · Find and Clean the Data** &nbsp;|&nbsp; Data Analytics Winter Internship, Yuva Intern

[📊 Cleaned Google Sheet](https://docs.google.com/spreadsheets/d/14ZGFOPbOgfoB_-yykVgU2EC2HFheyjJsQ6md5fu2YaE/edit?usp=sharing) &nbsp;·&nbsp; [📄 Full report (Word)](reports/Week1_Rainfall_Data_Cleaning_Report.docx) &nbsp;·&nbsp; [🧾 Cleaning log](data/cleaning_log.csv)

</div>

---

## ✨ At a glance

| | Raw file | Cleaned file |
|---|:---:|:---:|
| Rows | 4,116 | **4,112** |
| Columns | 19 | **22** |
| Cells holding the text `NA` | 134 | **0** |
| Numeric columns stored as text | 17 | **0** |
| Misspelt / outdated sub-division names | 230 rows | **0** |
| Months add up to the annual total | not checkable | **4,112 / 4,112** (max gap 0.4 mm) |

**The data:** monthly rainfall (mm) for the 36 meteorological sub-divisions of India, 1901–2015, published by the India Meteorological Department (IMD). One row = one sub-division in one year.

---

## 🔧 Cleaning pipeline

```mermaid
flowchart LR
    A[Raw CSV<br/>4,116 × 19] --> B[Load as text<br/>nothing guessed]
    B --> C[Rename headers<br/>lower_snake_case]
    C --> D[NA text → blanks<br/>17 columns → numbers]
    D --> E[Fix names<br/>Marathwada · Odisha · Title Case]
    E --> F[Drop 4 mostly-empty rows]
    F --> G[Impute 34 months<br/>median of same region + month]
    G --> H[Recalculate totals<br/>of 22 touched rows]
    H --> I[9 validation checks]
    I --> J[Cleaned CSV / XLSX<br/>4,112 × 22]
```

| # | What was wrong | Rows / cells | Fix |
|:-:|---|:-:|---|
| 1 | Headers in capitals with hyphens (`Jan-Feb`) | 19 | Renamed to `lower_snake_case` |
| 2 | Missing values typed as the text `NA` | 134 | True blanks, columns converted to numbers |
| 3 | `MATATHWADA` typo and outdated `ORISSA` | 115 + 115 | Corrected to `Marathwada` and `Odisha` |
| 4 | ALL-CAPS names, `year` stored as text | 3,886 / 4,116 | Title Case, integer |
| 5 | Rows with more than 6 of 12 months blank | 4 | Dropped (filling would be mostly invented) |
| 6 | Blank months that cannot be derived | 34 | Median of the same sub-division and calendar month |
| 7 | Totals that no longer add up after step 6 | 22 | Recalculated as the sum of months |

> **Why a month-specific median?** Rainfall is strongly seasonal. A yearly average would put the same value in July and January. Every imputed cell is listed in the `fixed_fields` column (for example `nov(median)`), so analysts can filter them out.

---

## 🔎 What the clean data says

The report lists five questions. Here are the answers, all computed from `rainfall_cleaned.csv` by [`scripts/analysis_charts.py`](scripts/analysis_charts.py).

### Q1 · Which regions are wettest and driest?
Arunachal Pradesh (3,435 mm), Coastal Karnataka (3,406 mm) and Konkan & Goa (2,978 mm) are the wettest. West Rajasthan (293 mm), Saurashtra & Kutch (495 mm) and Haryana-Delhi-Chandigarh (530 mm) are the driest. The wettest region gets **11.7×** the rainfall of the driest.

<img src="assets/q1_annual_by_subdivision.png" width="720" alt="Average annual rainfall by sub-division">

### Q2 · How much does the monsoon matter?
June–September brings **75.2%** of all rainfall. It exceeds 93% in Gujarat Region, Konkan & Goa and Saurashtra & Kutch, but only **35% in Tamil Nadu** (north-east monsoon, Oct–Dec) and 45% in Jammu & Kashmir.

<img src="assets/q2_monsoon_share.png" width="720" alt="Monsoon share of annual rainfall by sub-division">

### Q3 + Q4 · Wettest and driest years, and decade trends
Averaged across sub-divisions, **1961** was the wettest year (1,717 mm) and **1972** the driest (1,146 mm). The next driest were 2002, 2009, 1905 and 1965. Decade averages move between 1,307 mm (1900s) and 1,481 mm (1930s); the 2000s (1,334 mm) and 2010s (1,359 mm) sit below the mid-century level. A straight-line fit over all years is nearly flat (about −3 mm per decade), so year-to-year swings are far larger than any trend.

<img src="assets/q3_q4_national_trend.png" width="760" alt="India-wide average annual rainfall by year with decade averages">

### Q5 · When does it rain?
July is the wettest month in **24 of 36** sub-divisions. Tamil Nadu, Coastal Andhra Pradesh and Rayalseema peak in October. Winter (Jan–Feb) rain matters only in the north-west: Jammu & Kashmir gets 19% of its annual total then, Himachal Pradesh 14%, Punjab 9%.

<img src="assets/q5_monthly_heatmap.png" width="720" alt="Average monthly rainfall heatmap by sub-division">

> ⚠️ **Caveat:** "India-wide" numbers are a simple average over sub-divisions, not area-weighted. The 1900s decade has 9 years (1901–09) and the 2010s has 6 (2010–15).

---

## 📁 Repository structure

```
rainfall-data-cleaning-week1/
├── data/
│   ├── rainfall_raw.csv            # original file, untouched
│   ├── rainfall_cleaned.csv        # 4,112 rows × 22 columns
│   ├── rainfall_cleaned.xlsx       # + cleaning log, before/after, questions, data dictionary
│   └── cleaning_log.csv            # every change with its row count
├── scripts/
│   ├── rain_clean.py               # cleaning + validation pipeline
│   ├── analysis_charts.py          # the 5 questions → charts + insights.json
│   └── make_images.py              # before/after pictures used in the report
├── assets/                         # charts used in this README
├── reports/
│   └── Week1_Rainfall_Data_Cleaning_Report.docx
├── requirements.txt
└── LICENSE
```

## ▶️ Reproduce

```bash
pip install -r requirements.txt
python scripts/rain_clean.py data/rainfall_raw.csv data          # clean + validate
python scripts/analysis_charts.py data/rainfall_cleaned.csv assets   # charts
```

The cleaning script stops with an error if any of its 9 checks fails, so a bad file can never be exported.

## 🧩 New columns

| Column | Meaning |
|---|---|
| `fixed_fields` | Audit flag for imputed cells, e.g. `jul(median)` |
| `decade` | e.g. `1950s` |
| `monsoon_share_pct` | `jun_sep` as a percentage of `annual` |

## 📚 Sources

- Kaggle: [Rainfall in India](https://www.kaggle.com/datasets/rajanand/rainfall-in-india)
- Government source: [data.gov.in, Sub-divisional Monthly Rainfall](https://data.gov.in/resource/sub-divisional-monthly-rainfall-1901-2017)
- Copy used for this project: [Osprey-DS repository](https://github.com/Osprey-DS/Rainfall-Measurement-in-INDIA-in-the-time-of-1901-to-2015) (same 4,116 × 19 structure as the Kaggle file)

---

## 📈 Week 2: Statistical analysis & trend identification

Same cleaned data, now tested statistically: descriptive stats, normality tests, Mann-Kendall/Theil-Sen trends, Welch t-tests and Mann-Whitney, correlations with confidence intervals, and dry/wet-year anomaly detection.

| Finding | Result |
|---|---|
| National long-term trend | **None** (−2.5 mm/decade, Mann-Kendall p = 0.50); rainfall varies in multi-decade swings instead |
| Early (1901-57) vs late (1958-2015) | 31 mm drier, **not significant** (p = 0.16) |
| Jun-Sep vs annual total | r = **0.94** |
| Mean rainfall vs variability (36 sub-divisions) | Spearman ρ = **−0.71**: dry regions are the least reliable |
| Data-quality catch | Arunachal Pradesh drops ~37% in one year (1965): likely a measurement change, not climate |

![Trend](week2/charts/fig3_national_trend.png)

📄 [Week 2 report](reports/Week2_Rainfall_Statistical_Analysis_Report.docx) · 📊 [All raw outputs (14 sheets)](week2/week2_statistical_outputs.xlsx) · 🐍 [`scripts/week2_analysis.py`](scripts/week2_analysis.py)

```bash
python scripts/week2_analysis.py data/rainfall_cleaned.csv week2
```

---

## 👤 About me

Hi, I'm **Jay Sompura**, a B.Sc. Data Science student at Uttaranchal University, Dehradun, aiming for a data analyst role. I like turning messy real-world data into something people can act on, and I document every step so the work can be checked and reproduced.

| | |
|---|---|
| 🎓 **Education** | B.Sc. Data Science, Uttaranchal University (Semester 5) |
| 💼 **Experience** | Data Analytics Winter Internship, Yuva Intern (Dec 2026) · Data Engineering internship, Springer Capital (ongoing) · Data Analyst programme, BeeSkilled (completed) |
| 🧪 **Job simulations** | BCG X · Quantium · Deloitte Data Analytics (Forage) |
| 🛠️ **Skills** | Python · Pandas · NumPy · SQL · Power BI · Excel · Tableau · Scikit-learn · basic ML/DL |
| ✍️ **Also** | Runs **TrendPost India**, a monetised Blogger site on trending Indian news |

![Python](https://img.shields.io/badge/-Python-3776AB?logo=python&logoColor=white)
![Pandas](https://img.shields.io/badge/-Pandas-150458?logo=pandas&logoColor=white)
![NumPy](https://img.shields.io/badge/-NumPy-013243?logo=numpy&logoColor=white)
![SQL](https://img.shields.io/badge/-SQL-4479A1?logo=postgresql&logoColor=white)
![Power BI](https://img.shields.io/badge/-Power%20BI-F2C811?logo=powerbi&logoColor=black)
![Tableau](https://img.shields.io/badge/-Tableau-E97627?logo=tableau&logoColor=white)
![scikit-learn](https://img.shields.io/badge/-scikit--learn-F7931E?logo=scikitlearn&logoColor=white)
![Excel](https://img.shields.io/badge/-Excel-217346?logo=microsoftexcel&logoColor=white)

### 🔗 Links

| | |
|---|---|
| 🐙 **GitHub** | [github.com/jaysompura95](https://github.com/jaysompura95) |
| 📊 **This project's Google Sheet** | [Open the cleaned data](https://docs.google.com/spreadsheets/d/14ZGFOPbOgfoB_-yykVgU2EC2HFheyjJsQ6md5fu2YaE/edit?usp=sharing) |
| 📄 **This project's report** | [Word report](reports/Week1_Rainfall_Data_Cleaning_Report.docx) |

### 🧰 More projects

| Project | What it is |
|---|---|
| [f1-race-analytics](https://github.com/jaysompura95/f1-race-analytics) | Streamlit dashboard for Formula 1 race analytics |
| [-F1-Telemetry-Analysis](https://github.com/jaysompura95/-F1-Telemetry-Analysis) | Formula 1 telemetry analysis |
| [data-quality-framework](https://github.com/jaysompura95/data-quality-framework) | Data quality checks framework |
| [Fitness-Data-Analyst-Capstone](https://github.com/jaysompura95/Fitness-Data-Analyst-Capstone) | Fitness data analyst capstone project |
| [kirana-ledger-voice](https://github.com/jaysompura95/kirana-ledger-voice) | KiranaLedger Voice: voice-first udhar and stock tracking for kirana shops (Build for Bharat hackathon) |
| [visual-task-factory](https://github.com/jaysompura95/visual-task-factory) | Visual Task Factory (Innodata AI Hackathon) |
| [banknova-ai](https://github.com/jaysompura95/banknova-ai) | BankNova AI: digital wealth management (IDBI Innovate hackathon) |
| [mandimind-ai](https://github.com/jaysompura95/mandimind-ai) | MandiMind AI |
| [urban-air-assistant](https://github.com/jaysompura95/urban-air-assistant) | Urban air quality assistant |
| [pulsecheck](https://github.com/jaysompura95/pulsecheck) · [day-wrapped](https://github.com/jaysompura95/day-wrapped) | Smaller side projects |

---

<div align="center">

Built by **Jay Sompura** · B.Sc. Data Science, Uttaranchal University, Dehradun

</div>
