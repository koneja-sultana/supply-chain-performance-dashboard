# Loading the cleaned data into Snowflake (free trial)

Status: these steps are written from the Snowflake documentation. **They have not been run on a Snowflake account.** The SQL in this repo was tested on DuckDB only. It uses ANSI features that Snowflake also supports (CTEs, window functions, `STDDEV_SAMP`, `PERCENTILE_CONT ... WITHIN GROUP`), but check each query on your trial before relying on it.

## 1. Produce the clean files

```bash
python scripts/01_download.py && python scripts/02_clean.py
```

This writes five files to `data/clean/`: `dim_date.csv`, `dim_customer_geo.csv`, `dim_product.csv`, `dim_shipping.csv`, `fact_order_items.csv.gz`. All have a header row, comma separators and ISO dates (`yyyy-mm-dd`). No personal columns are present.

## 2. Create the warehouse, database and tables

Run in a Snowsight worksheet (a trial includes `COMPUTE_WH`; use an X-Small size):

```sql
CREATE DATABASE IF NOT EXISTS SUPPLY_CHAIN;
CREATE SCHEMA IF NOT EXISTS SUPPLY_CHAIN.PUBLIC;
USE SCHEMA SUPPLY_CHAIN.PUBLIC;
```

Then paste the contents of `sql/00_schema.sql`. It is plain Snowflake DDL (`CREATE OR REPLACE TABLE`, `DECIMAL`, `VARCHAR`, informational keys).

## 3. Create a file format and an internal stage

```sql
CREATE OR REPLACE FILE_FORMAT csv_fmt
  TYPE = CSV
  FIELD_OPTIONALLY_ENCLOSED_BY = '"'
  SKIP_HEADER = 1
  NULL_IF = ('', 'NULL')
  EMPTY_FIELD_AS_NULL = TRUE;

CREATE OR REPLACE STAGE clean_stage FILE_FORMAT = csv_fmt;
```

## 4. Upload the files to the stage

Option A, SnowSQL or the Snowflake CLI on your machine:

```sql
PUT file://data/clean/dim_date.csv          @clean_stage AUTO_COMPRESS=TRUE;
PUT file://data/clean/dim_customer_geo.csv  @clean_stage AUTO_COMPRESS=TRUE;
PUT file://data/clean/dim_product.csv       @clean_stage AUTO_COMPRESS=TRUE;
PUT file://data/clean/dim_shipping.csv      @clean_stage AUTO_COMPRESS=TRUE;
PUT file://data/clean/fact_order_items.csv.gz @clean_stage AUTO_COMPRESS=FALSE;
```

Option B, Snowsight: Data > Databases > SUPPLY_CHAIN > PUBLIC > Stages > CLEAN_STAGE > "+ Files".

Check: `LIST @clean_stage;`

## 5. COPY INTO each table

Load dimensions first, then the fact table. The CSV column order matches the table definitions. The columns are named anyway, so a mismatch fails loudly.

```sql
COPY INTO dim_date (date_key, full_date, year, quarter, month_num, month_start, month_label, day_of_week)
  FROM @clean_stage/dim_date.csv.gz;

COPY INTO dim_customer_geo (geo_key, market, region, country, state, city)
  FROM @clean_stage/dim_customer_geo.csv.gz;

COPY INTO dim_product (product_key, product_name, category_id, category_name, department_id, department_name)
  FROM @clean_stage/dim_product.csv.gz;

COPY INTO dim_shipping (shipping_key, shipping_mode, mode_rank)
  FROM @clean_stage/dim_shipping.csv.gz;

COPY INTO fact_order_items (order_item_id, order_id, date_key, product_key, geo_key, shipping_key,
    order_month, order_status, is_excluded, quantity, unit_price, discount_amount, discount_rate,
    sales, item_total, profit, scheduled_days, real_days, delay_days, is_late)
  FROM @clean_stage/fact_order_items.csv.gz;
```

## 6. Check row counts

These must match the log of `scripts/02_clean.py`:

```sql
SELECT 'fact_order_items' AS t, COUNT(*) AS n FROM fact_order_items   -- 180,519
UNION ALL SELECT 'dim_customer_geo', COUNT(*) FROM dim_customer_geo   -- 3,772
UNION ALL SELECT 'dim_product', COUNT(*) FROM dim_product             -- 118
UNION ALL SELECT 'dim_shipping', COUNT(*) FROM dim_shipping           -- 4
UNION ALL SELECT 'dim_date', COUNT(*) FROM dim_date;                  -- 1,127
```

And the KPI check (should give 62,897 orders, 42.7% on time):

```sql
SELECT COUNT(DISTINCT order_id) AS orders, ROUND(100*(1-AVG(is_late)),1) AS on_time_pct
FROM fact_order_items WHERE is_excluded = 0;
```

## 7. Run the business-question queries

Paste each file from `sql/` (`01_...` to `07_...`) into a worksheet. They use only the table names from `00_schema.sql`, so no edits are needed. Results should equal `outputs/*.csv` from `scripts/03_run_sql.py`.

## Notes

- Keys are informational in Snowflake. The Python ETL checks uniqueness and orphan keys before export.
- `is_late` and `is_excluded` are 0/1 `SMALLINT` instead of `BOOLEAN`, so the same SQL runs in both engines.
- Stop the warehouse (or let auto-suspend do it) after loading to save trial credits.
