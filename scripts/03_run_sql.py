"""Run every sql/NN_*.sql (except the schema) against the DuckDB database and
save each result to outputs/<file name>.csv."""
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "supply_chain.duckdb"
OUT = ROOT / "outputs"


def main():
    if not DB.exists():
        print("Database missing. Run scripts/02_clean.py first.")
        return 1
    OUT.mkdir(exist_ok=True)
    con = duckdb.connect(str(DB), read_only=True)
    for f in sorted((ROOT / "sql").glob("*.sql")):
        if f.name.startswith("00_"):
            continue
        df = con.execute(f.read_text()).df()
        df.to_csv(OUT / f"{f.stem}.csv", index=False)
        print(f"{f.name:42s} -> outputs/{f.stem}.csv  ({len(df)} rows)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
