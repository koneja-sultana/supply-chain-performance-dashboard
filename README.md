# Supply Chain Performance Dashboard

*Personal portfolio project using public data.*

A Python ETL, a DuckDB star schema, seven SQL business questions, a Plotly dashboard and a Tableau Public build guide. The data is 180,519 order lines from a DataCo supply chain, 2015 to early 2018.

![Dashboard](images/dashboard.png)

## Problem

An operations manager wants to know four things. Are deliveries on time? Which shipping modes and regions are the problem? Is it getting better? Where does the money come from? This project answers those with SQL on a clean star schema and shows the result on one dashboard.

## Data and licence

- **Dataset:** DataCo SMART SUPPLY CHAIN FOR BIG DATA ANALYSIS
- **Authors:** Fabian Constante, Fernando Silva, António Pereira
- **Source:** Mendeley Data, V5, DOI [10.17632/8gx2fvg2k6.5](https://doi.org/10.17632/8gx2fvg2k6.5), <https://data.mendeley.com/datasets/8gx2fvg2k6/5>
- **Licence:** CC BY 4.0. The data keeps its own licence. The code in this repo is MIT (see `LICENSE`).
- **Citation:** Constante, F., Silva, F., Pereira, A. (2019). DataCo SMART SUPPLY CHAIN FOR BIG DATA ANALYSIS. Mendeley Data, V5. https://doi.org/10.17632/8gx2fvg2k6.5

The raw file (about 93 MB) is not in the repo. `scripts/01_download.py` fetches it from Mendeley, or rebuilds it from a public GitHub mirror (McGill-MMA-EnterpriseAnalytics/DataCo_Supply_Chain) and checks it has 180,519 rows and 53 columns.

**Privacy.** The raw file has customer personal columns (names, email, password, street, product image links). `02_clean.py` never loads them. Nothing personal is in the clean files, the database, the dashboard or the notebook.

**Scope.** Cancelled/held orders are excluded from every KPI (7,754 order lines, 4.3%). KPIs cover the remaining 172,765 order lines and 62,897 orders.

## Approach

```
raw CSV  ->  02_clean.py (extract, transform, load)  ->  DuckDB star schema + clean CSVs
                                                          |-> sql/*.sql -> outputs/*.csv
                                                          |-> notebook, dashboard.html, tableau_extract.csv
```

- **ETL** (`scripts/02_clean.py`): parse dates, trim text, drop personal columns, derive `delay_days` (real minus scheduled shipping days), `is_late` (delay above 0), order month. Logs each step and fails on: wrong row count, duplicate item ids, nulls in key fields, orphan keys, or `is_late` disagreeing with the source's own late flag (it matches on every row). Re-runnable: it rebuilds the database each time.
- **Star schema:** `fact_order_items` plus `dim_customer_geo` (market, region, country, state, city), `dim_product`, `dim_shipping`, `dim_date`. DDL is in `sql/00_schema.sql`, written to be Snowflake-compatible. See `docs/SNOWFLAKE_LOAD.md` (written, not run on Snowflake).
- **SQL:** CTEs and window functions (`RANK`, `LAG`, moving average, running totals, window shares). Portable forms only.
- **On-time** means not late (on time or early).

## Key insights

1. **Headline:** 62,897 orders, $35.2M sales, $3.81M profit (10.8% margin). 42.7% of order lines arrive on time. Average delay is 0.57 days.
2. **Shipping mode explains the lateness.** Late rate by mode: First Class 100%, Second Class 79.8%, Same Day 47.9%, Standard Class 39.8%. Region has almost no effect. Second Class is darkest in every region on the heatmap, at about 2.0 days late.
3. **Paying for speed works only half way.** Real days: Same Day 0.48, First Class 2.0, Second Class 3.99, Standard Class 3.99. First Class is 2 days faster than Standard, Same Day about 3.5 days faster. Second Class is no faster than Standard (about 4 days) but promises 2, so it is late four times in five.
4. **Lead time is unpredictable in the two slower modes.** Standard and Second Class real days run from 2 to 6, with a standard deviation of about 1.4 days and roughly 20% of items at each value. First Class is always exactly 2 days (SD 0).
5. **No improvement over time.** Monthly late rate stays between 55.2% and 59.3% for 37 months. Yearly averages: 57.3% (2015), 57.5% (2016), 57.0% (2017).
6. **Profit is concentrated and discounts cost margin.** Fishing is 19% of profit ($732k). The top 10 categories make 90.2% of sales. No category loses money, but 18.7% of individual order lines do. Margin falls from 12.95% with no discount to 9.6% at 16% and above. The big categories have the same late rate as the rest (within about half a point of 57%).

## Business questions and files

| # | Question | File |
|---|---|---|
| 1 | On-time rate and delay by mode, market, region; worst combinations | `sql/01_otd_by_mode_market_region.sql` |
| 2 | Lead-time variance by mode | `sql/02a_...`, `sql/02b_...` |
| 3 | Late-delivery trend by month | `sql/03_late_trend_by_month.sql` |
| 4 | Sales, profit, margin by category and market; loss-makers | `sql/04a_...`, `sql/04b_...` |
| 5 | Discount band and margin | `sql/05_discount_impact.sql` |
| 6 | Top 10 categories: Pareto and late rate | `sql/06_top_categories_pareto_risk.sql` |
| 7 | Same Day vs First vs Standard: does faster pay off? | `sql/07_mode_speed_vs_promise.sql` |

## How to run

```bash
pip install -r requirements.txt
python scripts/01_download.py        # skips if data/raw already has the file
python scripts/02_clean.py           # builds data/supply_chain.duckdb and data/clean/*
python scripts/03_run_sql.py         # runs sql/*.sql, writes outputs/*.csv
python scripts/04_build_dashboard.py # dashboard/dashboard.html, tableau_extract.csv, images/
jupyter nbconvert --execute --to notebook --inplace notebooks/analysis.ipynb
```

Open `dashboard/dashboard.html` in a browser (self-contained, works offline).

## Repo map

```
scripts/     01_download, 02_clean (ETL), 03_run_sql, 04_build_dashboard
sql/         00_schema.sql (Snowflake-compatible DDL) + one file per question
data/clean/  star schema as CSV (fact is gzipped)
outputs/     query results
notebooks/   analysis.ipynb (executed)
dashboard/   dashboard.html, tableau_extract.csv
docs/        SNOWFLAKE_LOAD.md, TABLEAU_GUIDE.md
images/      screenshots
```

## Tableau

`dashboard/tableau_extract.csv` plus `docs/TABLEAU_GUIDE.md` rebuild the dashboard in Tableau Public in 30 to 45 minutes, with a checklist of expected numbers. A published workbook is not included yet.

## Limitations

- The delivery fields look simulated: First Class is always exactly 1 day late, Second Class and Standard real days are spread evenly from 2 to 6, and region has no effect. Findings describe this dataset, not a real carrier.
- Order volume drops from about 5,000 to about 2,000 lines a month from October 2017, so late-rate months after that are noisier.
- There is no shipping price in the data, so the cost of a faster mode cannot be weighed against the days saved.
- Margin is profit over list-price sales (before discount), as the source defines them.
- Not tested on Snowflake.
