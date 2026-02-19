"""
Data quality checks for Power BI – global market dataset.
Checks: completeness, uniqueness, referential integrity, validity.
Output: report for data prep and Power Query / DAX decisions.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime

DATA_DIR = Path(__file__).resolve().parent
OUT_DIR = DATA_DIR / "output"
OUT_DIR.mkdir(exist_ok=True)
REPORT_PATH = OUT_DIR / "data_quality_report_powerbi.md"


def pct(x, total):
    return f"{100 * x / total:.1f}%" if total else "N/A"


def run_checks():
    lines = []
    lines.append("# Data quality report for Power BI")
    lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
    lines.append("---\n")

    # ----- 1. Load dimension tables -----
    stores = pd.read_csv(DATA_DIR / "stores.csv")
    products = pd.read_csv(DATA_DIR / "products.csv")
    customers = pd.read_csv(DATA_DIR / "customers.csv", low_memory=False)
    employees = pd.read_csv(DATA_DIR / "employees.csv")
    discounts = pd.read_csv(DATA_DIR / "discounts.csv")

    # ----- 2. Table summaries & completeness -----
    def section(name):
        lines.append(f"\n## {name}\n")

    def table_quality(df, table_name, key_col):
        lines.append(f"### {table_name}")
        lines.append(f"- **Rows:** {len(df):,}")
        lines.append(f"- **Primary key:** `{key_col}`")
        dup = df.duplicated(subset=[key_col]).sum()
        if dup > 0:
            lines.append(f"- **Duplicate keys:** {dup:,} ({pct(dup, len(df))}) – **Fix before Power BI**")
        else:
            lines.append(f"- **Duplicate keys:** 0 – OK")
        nulls = df.isnull().sum()
        if nulls.any():
            lines.append("- **Nulls by column:**")
            for c in nulls[nulls > 0].index:
                lines.append(f"  - `{c}`: {nulls[c]:,} ({pct(nulls[c], len(df))})")
        else:
            lines.append("- **Nulls:** None – OK")
        lines.append("")

    section("1. Dimension tables – completeness & uniqueness")
    table_quality(stores, "stores", "Store ID")
    table_quality(products, "products", "Product ID")
    table_quality(customers, "customers", "Customer ID")
    table_quality(employees, "employees", "Employee ID")

    lines.append("### discounts")
    lines.append(f"- **Rows:** {len(discounts):,}")
    lines.append("- **Key:** (Start, End, Category, Sub Category, Description) – not unique by design (one row per category per campaign).")
    nulls_d = discounts.isnull().sum()
    if nulls_d.any():
        lines.append("- **Nulls by column:**")
        for c in nulls_d[nulls_d > 0].index:
            lines.append(f"  - `{c}`: {nulls_d[c]:,}")
    lines.append("")

    # ----- 3. Transactions (sampled/chunked) -----
    section("2. Fact table – transactions")
    lines.append("Loading transactions (chunked)...")
    chunks = []
    for chunk in pd.read_csv(DATA_DIR / "transactions.csv", chunksize=200_000, low_memory=False):
        chunks.append(chunk)
    trans = pd.concat(chunks, ignore_index=True)
    lines.append(f"- **Rows:** {len(trans):,}\n")

    # Completeness
    lines.append("- **Nulls by column:**")
    nulls_t = trans.isnull().sum()
    for c in trans.columns:
        n = nulls_t[c]
        if n > 0:
            lines.append(f"  - `{c}`: {n:,} ({pct(n, len(trans))})")
    if nulls_t.sum() == 0:
        lines.append("  - None – OK")
    lines.append("")

    # Key / grain
    lines.append("- **Grain:** One row per line item (Invoice ID + Line).")
    dup_inv_line = trans.duplicated(subset=["Invoice ID", "Line"]).sum()
    if dup_inv_line > 0:
        lines.append(f"- **Duplicate (Invoice ID, Line):** {dup_inv_line:,} – **Fix in Power BI** (e.g. remove duplicates)")
    else:
        lines.append("- **Duplicate (Invoice ID, Line):** 0 – OK")
    lines.append("")

    # ----- 4. Referential integrity -----
    section("3. Referential integrity (for relationships in Power BI)")
    store_ids = set(stores["Store ID"])
    product_ids = set(products["Product ID"])
    customer_ids = set(customers["Customer ID"])
    employee_ids = set(employees["Employee ID"])

    trans_store = set(trans["Store ID"].dropna().astype(int))
    trans_product = set(trans["Product ID"].dropna().astype(int))
    trans_customer = set(trans["Customer ID"].dropna().astype(int))
    trans_employee = set(trans["Employee ID"].dropna().astype(int))

    orphan_store = trans_store - store_ids
    orphan_product = trans_product - product_ids
    orphan_customer = trans_customer - customer_ids
    orphan_employee = trans_employee - employee_ids

    def ri_check(name, orphan_set, trans_set):
        if not orphan_set:
            lines.append(f"- **{name}:** All keys exist in dimension – OK")
        else:
            n = len(orphan_set)
            rows_aff = trans[trans[name].isin(orphan_set)].shape[0]
            lines.append(f"- **{name}:** {n:,} key(s) not in dimension → {rows_aff:,} fact rows affected – **Fix or filter in Power BI**")

    lines.append("Fact → Dimension:")
    ri_check("Store ID", orphan_store, trans_store)
    ri_check("Product ID", orphan_product, trans_product)
    ri_check("Customer ID", orphan_customer, trans_customer)
    ri_check("Employee ID", orphan_employee, trans_employee)
    lines.append("")

    # ----- 5. Validity (formats & ranges) -----
    section("4. Validity – formats and ranges")
    trans["Date"] = pd.to_datetime(trans["Date"], errors="coerce")
    date_null = trans["Date"].isnull().sum()
    lines.append("- **Transaction Date:**")
    lines.append(f"  - Null / unparseable: {date_null:,} rows")
    qty_neg = qty_zero = rev_neg = price_neg = disc_bad = 0
    if "Quantity" in trans.columns:
        qty_neg = (trans["Quantity"] < 0).sum()
        qty_zero = (trans["Quantity"] == 0).sum()
        lines.append(f"- **Quantity:** negative={qty_neg:,}, zero={qty_zero:,}")
    if "Line Total" in trans.columns:
        rev_neg = (trans["Line Total"] < 0).sum()
        lines.append(f"- **Line Total:** negative={rev_neg:,} (returns/adjustments if expected)")
    if "Unit Price" in trans.columns:
        price_neg = (trans["Unit Price"] < 0).sum()
        lines.append(f"- **Unit Price:** negative={price_neg:,}")
    if "Discount" in trans.columns:
        disc_bad = ((trans["Discount"] < 0) | (trans["Discount"] > 1)).sum()
        lines.append(f"- **Discount:** outside [0,1]: {disc_bad:,}")
    lines.append("")

    # Currency mix
    if "Currency" in trans.columns:
        lines.append("- **Currency:**")
        for cur, cnt in trans["Currency"].value_counts().head(10).items():
            lines.append(f"  - {cur}: {cnt:,}")
    lines.append("")

    # ----- 6. Data types (Power BI readiness) -----
    section("5. Data types – Power BI")
    lines.append("Recommended types when loading:")
    lines.append("- **stores:** Store ID (Whole Number), Latitude/Longitude (Decimal), Number of Employees (Whole Number)")
    lines.append("- **products:** Product ID (Whole Number), Production Cost (Decimal)")
    lines.append("- **customers:** Customer ID (Whole Number), Date Of Birth (Date)")
    lines.append("- **employees:** Employee ID (Whole Number), Store ID (Whole Number)")
    lines.append("- **transactions:** Invoice ID (Text), Line (Whole Number), Date (Date/time), Unit Price, Line Total, Discount (Decimal), Store ID, Product ID, Customer ID, Employee ID (Whole Number)")
    lines.append("- **discounts:** Start, End (Date), Discont (Decimal 0–1)")
    lines.append("")

    # ----- 7. Summary & recommendations -----
    section("6. Summary and Power BI recommendations")
    issues = []
    if dup_inv_line > 0:
        issues.append("Remove duplicate (Invoice ID, Line) in Power Query or source.")
    if orphan_store or orphan_product or orphan_customer or orphan_employee:
        issues.append("Orphan keys in transactions: filter rows or fix dimension tables before building relationships.")
    if nulls_t.get("Customer ID", 0) and nulls_t.get("Customer ID", 0) > 0:
        issues.append("Null Customer ID: decide whether to filter or use a placeholder in dimension.")
    if rev_neg > 0:
        issues.append("Negative Line Total: keep for returns; use separate measure for net revenue if needed.")

    if issues:
        lines.append("**Actions before or in Power BI:**")
        for i, issue in enumerate(issues, 1):
            lines.append(f"{i}. {issue}")
    else:
        lines.append("No critical issues; you can build relationships and measures after setting correct data types.")
    lines.append("")
    lines.append("**Relationship model:** stores (1) → (*) transactions [Store ID]; products (1) → (*) transactions [Product ID]; customers (1) → (*) transactions [Customer ID]; employees (1) → (*) transactions [Employee ID]. Use discounts as a separate table or merge by date/category in Power Query.")
    lines.append("")

    return "\n".join(lines), {
        "trans_rows": len(trans),
        "dup_inv_line": dup_inv_line,
        "orphan_store": len(orphan_store),
        "orphan_product": len(orphan_product),
        "orphan_customer": len(orphan_customer),
        "orphan_employee": len(orphan_employee),
        "date_null": date_null,
        "rev_neg": rev_neg,
        "stores_rows": len(stores),
        "products_rows": len(products),
        "customers_rows": len(customers),
        "employees_rows": len(employees),
    }


def main():
    report, metrics = run_checks()
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write(report)
    # CSV summary for Power BI
    summary = pd.DataFrame([{"metric": k, "value": v} for k, v in metrics.items()])
    summary.to_csv(OUT_DIR / "data_quality_summary_powerbi.csv", index=False)
    print("Report written to:", REPORT_PATH)
    print("Summary CSV (for Power BI):", OUT_DIR / "data_quality_summary_powerbi.csv")


if __name__ == "__main__":
    main()
