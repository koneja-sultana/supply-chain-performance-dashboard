"""ETL: raw DataCo CSV -> cleaned star schema in DuckDB (+ CSV exports).

Extract   read the raw latin-1 CSV
Transform types, dates, drop personal columns, derive delay / lead-time fields
Load      create tables from sql/00_schema.sql, insert, export CSVs, check counts

Re-runnable: the database file and clean CSVs are rebuilt every time.
"""
import logging
import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "DataCoSupplyChainDataset.csv"
CLEAN = ROOT / "data" / "clean"
DB = ROOT / "data" / "supply_chain.duckdb"
SCHEMA = ROOT / "sql" / "00_schema.sql"
EXPECTED_ROWS = 180_519

# Orders that are cancelled or on hold for review. Kept in the fact table with
# is_excluded = 1 so row counts reconcile, but left out of every KPI.
EXCLUDED_STATUSES = {"CANCELED", "SUSPECTED_FRAUD"}

# Columns we read. Everything else (names, email, password, street, zip,
# product image, coordinates, etc.) is never loaded.
USE = {
    "Order Item Id": "order_item_id", "Order Id": "order_id",
    "order date (DateOrders)": "order_ts", "Order Status": "order_status_raw",
    "Shipping Mode": "shipping_mode",
    "Days for shipping (real)": "real_days", "Days for shipment (scheduled)": "scheduled_days",
    "Market": "market", "Order Region": "region", "Order Country": "country",
    "Order State": "state", "Order City": "city",
    "Product Card Id": "product_key", "Product Name": "product_name",
    "Category Id": "category_id", "Category Name": "category_name",
    "Department Id": "department_id", "Department Name": "department_name",
    "Order Item Quantity": "quantity", "Order Item Product Price": "unit_price",
    "Order Item Discount": "discount_amount", "Order Item Discount Rate": "discount_rate",
    "Sales": "sales", "Order Item Total": "item_total", "Benefit per order": "profit",
    "Late_delivery_risk": "late_flag_source",
}
MODE_RANK = {"Same Day": 1, "First Class": 2, "Second Class": 3, "Standard Class": 4}

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")
log = logging.getLogger("etl")


def extract():
    log.info("Reading %s", RAW.name)
    df = pd.read_csv(RAW, encoding="latin-1", usecols=list(USE), low_memory=False).rename(columns=USE)
    log.info("Extracted %d rows, %d columns kept (of 53)", len(df), df.shape[1])
    return df


def transform(df):
    df = df.copy()
    n0 = len(df)
    for c in ("market", "region", "country", "state", "city", "shipping_mode",
              "category_name", "department_name", "product_name"):
        df[c] = df[c].astype("string").str.strip().str.replace(r"\s+", " ", regex=True)
    df["order_ts"] = pd.to_datetime(df["order_ts"], format="%Y-%m-%d %H:%M:%S", errors="raise")
    df["order_date"] = df["order_ts"].dt.normalize()
    df["order_month"] = df["order_date"].dt.to_period("M").dt.to_timestamp()
    df["date_key"] = df["order_date"].dt.strftime("%Y%m%d").astype(int)
    df["delay_days"] = df["real_days"] - df["scheduled_days"]
    df["is_late"] = (df["delay_days"] > 0).astype(int)
    df["is_excluded"] = df["order_status_raw"].isin(EXCLUDED_STATUSES).astype(int)
    # Do not carry the excluded status names forward, only a neutral label.
    df["order_status"] = df["order_status_raw"].where(df["is_excluded"] == 0, "EXCLUDED")
    df = df.drop(columns=["order_status_raw", "order_ts"])
    assert len(df) == n0
    return df


def validate(df):
    log.info("Validation checks")
    assert len(df) == EXPECTED_ROWS, f"row count {len(df)} != {EXPECTED_ROWS}"
    assert df["order_item_id"].is_unique, "duplicate order_item_id"
    crit = ["order_item_id", "order_id", "date_key", "shipping_mode", "market", "region",
            "sales", "profit", "real_days", "scheduled_days"]
    nulls = df[crit].isna().sum()
    assert nulls.sum() == 0, f"nulls in critical columns:\n{nulls[nulls > 0]}"
    # Our late rule must match the source's own late flag exactly.
    live = df["is_excluded"] == 0
    mismatch = (df.loc[live, "is_late"] != df.loc[live, "late_flag_source"]).sum()
    assert mismatch == 0, f"{mismatch} rows where is_late disagrees with source late flag"
    assert (df["real_days"] >= 0).all() and (df["scheduled_days"] > -1).all()
    assert df["shipping_mode"].isin(MODE_RANK).all(), "unknown shipping mode"
    log.info("  rows=%d, unique item ids, no nulls in key columns, is_late matches source flag", len(df))
    log.info("  excluded (cancelled/held) rows: %d (%.1f%%)", df["is_excluded"].sum(), 100 * df["is_excluded"].mean())
    log.info("  order dates %s to %s", df["order_month"].min().date(), df["order_date"].max().date())


def build_dims(df):
    dates = pd.DataFrame({"full_date": pd.date_range(df["order_date"].min(), df["order_date"].max(), freq="D")})
    dates["date_key"] = dates["full_date"].dt.strftime("%Y%m%d").astype(int)
    dates["year"] = dates["full_date"].dt.year
    dates["quarter"] = dates["full_date"].dt.quarter
    dates["month_num"] = dates["full_date"].dt.month
    dates["month_start"] = dates["full_date"].dt.to_period("M").dt.to_timestamp()
    dates["month_label"] = dates["full_date"].dt.strftime("%Y-%m")
    dates["day_of_week"] = dates["full_date"].dt.dayofweek + 1
    dates = dates[["date_key", "full_date", "year", "quarter", "month_num", "month_start", "month_label", "day_of_week"]]

    geo_cols = ["market", "region", "country", "state", "city"]
    geo = df[geo_cols].drop_duplicates().sort_values(geo_cols, na_position="last").reset_index(drop=True)
    geo.insert(0, "geo_key", geo.index + 1)

    prod_cols = ["product_key", "product_name", "category_id", "category_name", "department_id", "department_name"]
    prod = df[prod_cols].drop_duplicates("product_key").sort_values("product_key").reset_index(drop=True)
    assert df.groupby("product_key")[prod_cols[1:]].nunique().max().max() == 1, "product attributes not unique per key"

    ship = pd.DataFrame({"shipping_mode": list(MODE_RANK), "mode_rank": list(MODE_RANK.values())})
    ship.insert(0, "shipping_key", ship["mode_rank"])

    fact = (df.merge(geo, on=geo_cols, how="left")
              .merge(ship[["shipping_key", "shipping_mode"]], on="shipping_mode", how="left"))
    assert fact["geo_key"].notna().all() and fact["shipping_key"].notna().all()
    fact_cols = ["order_item_id", "order_id", "date_key", "product_key", "geo_key", "shipping_key",
                 "order_month", "order_status", "is_excluded", "quantity", "unit_price", "discount_amount",
                 "discount_rate", "sales", "item_total", "profit", "scheduled_days", "real_days",
                 "delay_days", "is_late"]
    fact = fact[fact_cols].sort_values("order_item_id").reset_index(drop=True)
    fact["order_month"] = fact["order_month"].dt.date
    return {"dim_date": dates, "dim_customer_geo": geo, "dim_product": prod,
            "dim_shipping": ship, "fact_order_items": fact}


def load(tables):
    DB.parent.mkdir(parents=True, exist_ok=True)
    if DB.exists():
        DB.unlink()
    CLEAN.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB))
    con.execute(SCHEMA.read_text())
    for name in ("dim_date", "dim_customer_geo", "dim_product", "dim_shipping", "fact_order_items"):
        t = tables[name]
        con.register("stage", t)
        cols = ", ".join(t.columns)
        con.execute(f"INSERT INTO {name} ({cols}) SELECT {cols} FROM stage")
        con.unregister("stage")
        n = con.execute(f"SELECT COUNT(*) FROM {name}").fetchall()[0][0]
        assert n == len(t), f"{name}: loaded {n}, expected {len(t)}"
        out = CLEAN / (f"{name}.csv.gz" if name == "fact_order_items" else f"{name}.csv")
        t.to_csv(out, index=False)
        log.info("Loaded %-18s %8d rows -> %s", name, n, out.name)
    # referential checks
    for fk, dim in (("date_key", "dim_date"), ("product_key", "dim_product"),
                    ("geo_key", "dim_customer_geo"), ("shipping_key", "dim_shipping")):
        bad = con.execute(f"SELECT COUNT(*) FROM fact_order_items f LEFT JOIN {dim} d USING ({fk}) WHERE d.{fk} IS NULL").fetchall()[0][0]
        assert bad == 0, f"{bad} orphan rows on {fk}"
    log.info("Referential checks passed")
    con.close()


def main():
    if not RAW.exists():
        log.error("Missing %s. Run scripts/01_download.py first.", RAW)
        return 1
    df = extract()
    df = transform(df)
    validate(df)
    load(build_dims(df))
    log.info("Done. Database: %s", DB)
    return 0


if __name__ == "__main__":
    sys.exit(main())
