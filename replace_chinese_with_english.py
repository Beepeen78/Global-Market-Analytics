"""
Replace Chinese text with English in source CSVs (stores, products, employees, customers).
Run from project root. Overwrites files in place.
"""

import pandas as pd
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent

# Store ID -> English city name (for employees)
STORE_CITY = {6: "Shanghai", 7: "Beijing", 8: "Guangzhou", 9: "Shenzhen", 10: "Chongqing"}

# Country/City/Store name replacements
REPLACEMENTS = {
    "中国": "China",
    "上海": "Shanghai",
    "北京": "Beijing",
    "广州": "Guangzhou",
    "深圳": "Shenzhen",
    "重庆": "Chongqing",
}


def fix_stores():
    path = DATA_DIR / "stores.csv"
    df = pd.read_csv(path)
    df["Country"] = df["Country"].replace(REPLACEMENTS)
    df["City"] = df["City"].replace(REPLACEMENTS)
    for cn, en in REPLACEMENTS.items():
        df["Store Name"] = df["Store Name"].astype(str).str.replace(cn, en, regex=False)
    df.to_csv(path, index=False)
    print("Updated stores.csv")


def fix_products():
    path = DATA_DIR / "products.csv"
    df = pd.read_csv(path)
    if "Description ZH" in df.columns:
        df["Description ZH"] = ""
        df.to_csv(path, index=False)
        print("Cleared Description ZH in products.csv")
    else:
        print("No Description ZH in products.csv")


def fix_employees():
    path = DATA_DIR / "employees.csv"
    df = pd.read_csv(path)
    mask = df["Store ID"].isin(STORE_CITY.keys())
    city = df["Store ID"].map(STORE_CITY)
    # Replace Chinese names with "Position - City" and make unique (e.g. "Sales Associate - Shanghai 2")
    new_names = df["Name"].copy()
    for idx in df.index:
        if not mask[idx]:
            continue
        pos = df.at[idx, "Position"]
        c = city[idx]
        base = f"{pos} - {c}"
        new_names[idx] = base
    # Make duplicates unique by appending 1, 2, 3...
    seen = {}
    for idx in df.index:
        if not mask[idx]:
            continue
        n = new_names[idx]
        seen[n] = seen.get(n, 0) + 1
        if seen[n] > 1:
            new_names[idx] = f"{n} {seen[n]}"
    df.loc[mask, "Name"] = new_names[mask].values
    df.to_csv(path, index=False)
    print("Updated employees.csv (China store names -> English)")


def fix_customers():
    path = DATA_DIR / "customers.csv"
    df = pd.read_csv(path, low_memory=False)
    for col in ["Country", "City"]:
        if col in df.columns:
            df[col] = df[col].replace(REPLACEMENTS)
    df.to_csv(path, index=False)
    print("Updated customers.csv (Country, City)")


def main():
    fix_stores()
    fix_products()
    fix_employees()
    fix_customers()
    print("\nDone. Chinese text replaced with English in stores, products, employees, customers.")


if __name__ == "__main__":
    main()
