"""
Apply data quality recommendations for Power BI.
1. Deduplicate transactions on (Invoice ID, Line) and export clean CSV.
2. Optionally validate and report what was removed.
"""

import pandas as pd
from pathlib import Path
from datetime import datetime

DATA_DIR = Path(__file__).resolve().parent
OUT_DIR = DATA_DIR / "output"
OUT_DIR.mkdir(exist_ok=True)
TRANS_PATH = DATA_DIR / "transactions.csv"
OUT_TRANS_PATH = OUT_DIR / "transactions_deduplicated.csv"
LOG_PATH = OUT_DIR / "powerbi_prepare_log.txt"


def main():
    log = []
    log.append(f"Prepare data for Power BI – {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    log.append("")

    log.append("Loading transactions (chunked)...")
    chunks = []
    for chunk in pd.read_csv(TRANS_PATH, chunksize=200_000, low_memory=False):
        chunks.append(chunk)
    trans = pd.concat(chunks, ignore_index=True)
    n_before = len(trans)
    log.append(f"  Loaded {n_before:,} rows.")

    log.append("Removing duplicates on (Invoice ID, Line), keeping first...")
    trans_clean = trans.drop_duplicates(subset=["Invoice ID", "Line"], keep="first")
    n_after = len(trans_clean)
    n_removed = n_before - n_after
    log.append(f"  Removed {n_removed:,} duplicate rows.")
    log.append(f"  Output rows: {n_after:,}")

    trans_clean["Is_Return"] = trans_clean["Line Total"] < 0
    log.append("Writing deduplicated transactions (with Is_Return flag)...")
    trans_clean.to_csv(OUT_TRANS_PATH, index=False, date_format="%Y-%m-%d %H:%M:%S")
    log.append(f"  Saved: {OUT_TRANS_PATH} (Is_Return added for returns handling)")

    with open(LOG_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(log))

    print("\n".join(log))
    print("\nLog:", LOG_PATH)


if __name__ == "__main__":
    main()
