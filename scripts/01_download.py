"""Download the DataCo Smart Supply Chain dataset into data/raw/. Idempotent.

Official source:
  Constante, F., Silva, F., Pereira, A. (2019). "DataCo SMART SUPPLY CHAIN FOR
  BIG DATA ANALYSIS". Mendeley Data, V5. DOI 10.17632/8gx2fvg2k6.5
  https://data.mendeley.com/datasets/8gx2fvg2k6/5   Licence: CC BY 4.0

Order of attempts:
  1. Official Mendeley file URL.
  2. GitHub mirror (McGill-MMA-EnterpriseAnalytics/DataCo_Supply_Chain):
     data/raw/Q1_2015.csv + data/raw/future_data.csv, concatenated. This gives
     the same 180,519 rows. The result is checked against that row count.
Manual route: download the zip from the Mendeley page and put
DataCoSupplyChainDataset.csv and DescriptionDataCoSupplyChain.csv in data/raw/.
"""
import io
import sys
from pathlib import Path

import pandas as pd
import requests

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
TARGET = RAW / "DataCoSupplyChainDataset.csv"
EXPECTED_ROWS, EXPECTED_COLS = 180_519, 53
MENDELEY = ("https://data.mendeley.com/public-files/datasets/8gx2fvg2k6/files/"
            "72784be5-36d3-44fe-b75d-0edbf1999f65/file_downloaded")
MIRROR = "https://raw.githubusercontent.com/McGill-MMA-EnterpriseAnalytics/DataCo_Supply_Chain/{branch}/data/raw/{f}"


def check(df):
    return df.shape == (EXPECTED_ROWS, EXPECTED_COLS)


def from_mendeley():
    r = requests.get(MENDELEY, timeout=120)
    r.raise_for_status()
    df = pd.read_csv(io.BytesIO(r.content), encoding="latin-1", low_memory=False)
    if not check(df):
        raise ValueError(f"unexpected shape {df.shape}")
    TARGET.write_bytes(r.content)


def from_mirror():
    for branch in ("main", "master"):
        try:
            parts = []
            for f in ("Q1_2015.csv", "future_data.csv"):
                r = requests.get(MIRROR.format(branch=branch, f=f), timeout=300)
                r.raise_for_status()
                parts.append(pd.read_csv(io.BytesIO(r.content), encoding="latin-1", low_memory=False))
            df = pd.concat(parts, ignore_index=True)
            if not check(df):
                raise ValueError(f"unexpected shape {df.shape}")
            df.to_csv(TARGET, index=False, encoding="latin-1", errors="replace")
            return
        except Exception as e:  # try the next branch name
            print(f"  mirror branch {branch} failed: {e}")
    raise RuntimeError("mirror failed")


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    if TARGET.exists():
        print(f"{TARGET.name} already present ({TARGET.stat().st_size/1e6:.0f} MB), skipping download.")
        return 0
    for name, fn in (("Mendeley", from_mendeley), ("GitHub mirror", from_mirror)):
        try:
            print(f"Trying {name} ...")
            fn()
            print(f"Saved {TARGET}")
            return 0
        except Exception as e:
            print(f"  {name} failed: {e}")
    print("Download failed. Get the file manually from https://data.mendeley.com/datasets/8gx2fvg2k6/5")
    return 1


if __name__ == "__main__":
    sys.exit(main())
