"""
Handle nulls and returns for Power BI.
1. Fill nulls in products (Color, Sizes), customers (Job Title), discounts (Category, Sub Category).
2. Add Is_Return flag to transactions_deduplicated and optionally regenerate it with the flag.
"""

import pandas as pd
from pathlib import Path
from datetime import datetime

DATA_DIR = Path(__file__).resolve().parent
OUT_DIR = DATA_DIR / "output"
OUT_DIR.mkdir(exist_ok=True)
LOG_PATH = OUT_DIR / "handle_nulls_returns_log.txt"


def fill_nulls_products():
    path = DATA_DIR / "products.csv"
    df = pd.read_csv(path)
    for col in ["Color", "Sizes"]:
        if col in df.columns:
            df[col] = df[col].fillna("Unknown")
    df.to_csv(path, index=False)
    print("Products: filled nulls in Color, Sizes with 'Unknown'")


def fill_nulls_customers():
    path = DATA_DIR / "customers.csv"
    print("Customers: loading (chunked)...")
    chunks = []
    for chunk in pd.read_csv(path, chunksize=200_000, low_memory=False):
        if "Job Title" in chunk.columns:
            chunk["Job Title"] = chunk["Job Title"].fillna("Unknown")
        chunks.append(chunk)
    df = pd.concat(chunks, ignore_index=True)
    df.to_csv(path, index=False)
    print("Customers: filled nulls in Job Title with 'Unknown'")


def fill_nulls_discounts():
    path = DATA_DIR / "discounts.csv"
    df = pd.read_csv(path)
    if "Category" in df.columns:
        df["Category"] = df["Category"].fillna("All")
    if "Sub Category" in df.columns:
        df["Sub Category"] = df["Sub Category"].fillna("All")
    df.to_csv(path, index=False)
    print("Discounts: filled nulls in Category, Sub Category with 'All'")


def add_returns_flag_to_transactions():
    path = OUT_DIR / "transactions_deduplicated.csv"
    if not path.exists():
        print("transactions_deduplicated.csv not found. Run prepare_data_for_powerbi.py first.")
        return
    print("Transactions: loading and adding Is_Return...")
    df = pd.read_csv(path, low_memory=False)
    if "Line Total" not in df.columns:
        print("No Line Total column in transactions.")
        return
    df["Is_Return"] = df["Line Total"] < 0
    df.to_csv(path, index=False)
    n_returns = df["Is_Return"].sum()
    print(f"Transactions: added Is_Return column. Rows with return: {n_returns:,}")


def main():
    log = [f"Handle nulls and returns – {datetime.now().strftime('%Y-%m-%d %H:%M')}", ""]
    fill_nulls_products()
    fill_nulls_customers()
    fill_nulls_discounts()
    add_returns_flag_to_transactions()
    log.append("\nDone. Nulls filled; Is_Return added to transactions_deduplicated.")
    with open(LOG_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(log))
    print("\nDone. Nulls filled; Is_Return added to transactions_deduplicated.")


if __name__ == "__main__":
    main()
