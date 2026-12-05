# Week 1: Find and Clean the Data (Rainfall in India, 1901-2015)

Cleaning of the IMD sub-division monthly rainfall dataset (36 sub-divisions, 1901-2015).

| | Raw | Cleaned |
|---|---|---|
| Rows | 4,116 | 4,112 |
| Columns | 19 | 22 |
| Text `NA` cells | 134 | 0 |

## What was cleaned
- Text `NA` converted to blanks; all 17 rainfall columns converted to numbers
- Headers renamed to `lower_snake_case`
- Sub-division names fixed (Matathwada -> Marathwada, Orissa -> Odisha) and set to Title Case
- 4 mostly-empty rows dropped; 34 blank months imputed with the median of the same sub-division and month
- Totals of touched rows recalculated; every fixed cell is listed in the `fixed_fields` column
- Added `decade` and `monsoon_share_pct`

Full list with row counts: `data/cleaning_log.csv`.

## Cleaned Google Sheet
https://docs.google.com/spreadsheets/d/14ZGFOPbOgfoB_-yykVgU2EC2HFheyjJsQ6md5fu2YaE/edit?usp=sharing

## Source
- Kaggle: https://www.kaggle.com/datasets/rajanand/rainfall-in-india
- data.gov.in: https://data.gov.in/resource/sub-divisional-monthly-rainfall-1901-2017
- Copy used: https://github.com/Osprey-DS/Rainfall-Measurement-in-INDIA-in-the-time-of-1901-to-2015

## Structure
```
data/        rainfall_raw.csv, rainfall_cleaned.csv, rainfall_cleaned.xlsx, cleaning_log.csv
scripts/     rain_clean.py, make_images.py
reports/     Week1_Rainfall_Data_Cleaning_Report.docx
```

## Reproduce
```
pip install pandas numpy openpyxl matplotlib
python scripts/rain_clean.py data/rainfall_raw.csv data
```
