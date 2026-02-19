"""
Global Market Fashion Analytics
================================
1. Store Manager Performance vs Store Performance (controlled for location/size)
2. Discount Effectiveness & Margin Erosion
3. Fashion Seasonality & Collection Launch Analysis
4. Cross-sell / Outfit Bundling Insights
"""

import os
import pandas as pd
import numpy as np
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent
OUT_DIR = DATA_DIR / "output"
OUT_DIR.mkdir(exist_ok=True)


# ============== DATA LOADING ==============

def load_transactions(chunksize=500_000):
    """Load transactions in chunks and return single DataFrame."""
    chunks = []
    for chunk in pd.read_csv(
        DATA_DIR / "transactions.csv",
        parse_dates=["Date"],
        chunksize=chunksize,
        low_memory=False,
    ):
        chunks.append(chunk)
    return pd.concat(chunks, ignore_index=True)


def load_all():
    """Load all datasets."""
    stores = pd.read_csv(DATA_DIR / "stores.csv")
    employees = pd.read_csv(DATA_DIR / "employees.csv")
    products = pd.read_csv(DATA_DIR / "products.csv", usecols=["Product ID", "Category", "Sub Category", "Production Cost"])
    discounts = pd.read_csv(DATA_DIR / "discounts.csv")
    discounts["Start"] = pd.to_datetime(discounts["Start"])
    discounts["End"] = pd.to_datetime(discounts["End"])
    # Rename typo column
    if "Discont" in discounts.columns:
        discounts = discounts.rename(columns={"Discont": "DiscountPct"})
    print("Loading transactions (chunked)...")
    trans = load_transactions()
    print(f"Transactions: {len(trans):,} rows")
    return stores, employees, products, discounts, trans


# ============== 1. STORE MANAGER PERFORMANCE VS STORE PERFORMANCE ==============

def analyze_store_manager_performance(stores, employees, products, trans):
    """
    Compare store performance controlling for location (Country) and size (Number of Employees).
    Metrics: revenue per employee, profit per employee; no sqm in data so use employee count as size proxy.
    Performance index: rank stores/managers within region; flag over/under-performers.
    """
    # Merge transactions with product cost for profit
    trans_prod = trans.merge(products[["Product ID", "Production Cost"]], on="Product ID", how="left")
    trans_prod["Cost"] = trans_prod["Production Cost"] * trans_prod["Quantity"]
    trans_prod["Profit"] = trans_prod["Line Total"] - trans_prod["Cost"]

    # Store-level aggregates (use Line Total for revenue; sum by Store ID)
    store_agg = trans_prod.groupby("Store ID").agg(
        Revenue=("Line Total", "sum"),
        Profit=("Profit", "sum"),
        Units=("Quantity", "sum"),
    ).reset_index()

    store_metrics = store_agg.merge(
        stores[["Store ID", "Country", "City", "Store Name", "Number of Employees"]],
        on="Store ID",
        how="left",
    )
    store_metrics = store_metrics.rename(columns={"Number of Employees": "NumEmployees"})
    store_metrics["Revenue_per_Employee"] = store_metrics["Revenue"] / store_metrics["NumEmployees"].clip(lower=1)
    store_metrics["Profit_per_Employee"] = store_metrics["Profit"] / store_metrics["NumEmployees"].clip(lower=1)
    # Size proxy: use employee count (no sqm). Optional: revenue per "size unit" = same as per employee here.
    store_metrics["Revenue_per_Size_Proxy"] = store_metrics["Revenue_per_Employee"]

    # Performance index by region (Country): z-score or rank within country
    store_metrics["Revenue_per_Employee_Region_Mean"] = store_metrics.groupby("Country")["Revenue_per_Employee"].transform("mean")
    store_metrics["Revenue_per_Employee_Region_Std"] = store_metrics.groupby("Country")["Revenue_per_Employee"].transform("std")
    store_metrics["Performance_Index"] = np.where(
        store_metrics["Revenue_per_Employee_Region_Std"] > 0,
        (store_metrics["Revenue_per_Employee"] - store_metrics["Revenue_per_Employee_Region_Mean"]) / store_metrics["Revenue_per_Employee_Region_Std"],
        0,
    )
    store_metrics["Region_Rank"] = store_metrics.groupby("Country")["Revenue_per_Employee"].rank(ascending=False, method="min")
    store_metrics["Performer_Type"] = np.where(store_metrics["Performance_Index"] > 0.5, "Over-performer",
                                    np.where(store_metrics["Performance_Index"] < -0.5, "Under-performer", "In-line"))

    # Manager: get Store Manager per store
    managers = employees[employees["Position"] == "Store Manager"][["Employee ID", "Store ID", "Name"]].rename(columns={"Name": "Manager_Name"})
    store_metrics = store_metrics.merge(managers, on="Store ID", how="left")
    store_metrics = store_metrics.rename(columns={"Employee ID": "Manager_Employee_ID"})

    # Manager-level revenue (optional: revenue attributed to manager's store)
    report_store = store_metrics[[
        "Store ID", "Store Name", "Country", "City", "NumEmployees",
        "Revenue", "Profit", "Revenue_per_Employee", "Profit_per_Employee",
        "Performance_Index", "Region_Rank", "Performer_Type", "Manager_Name",
    ]].sort_values(["Country", "Region_Rank"])

    report_store.to_csv(OUT_DIR / "1_store_manager_performance.csv", index=False)
    print(f"\n[1] Store/Manager performance saved: {OUT_DIR / '1_store_manager_performance.csv'}")
    return store_metrics, report_store


# ============== 2. DISCOUNT EFFECTIVENESS & MARGIN EROSION ==============

def analyze_discount_effectiveness(products, discounts, trans):
    """
    For each discount type/level: uplift in revenue, units, and margin drop.
    Classify: profitable, volume-only, margin-killer. Recommend keep/tweak/drop.
    """
    # Build discount calendar: one row per (date, Category, Sub Category, Description, DiscountPct)
    discount_rows = []
    for _, r in discounts.drop_duplicates(subset=["Description", "DiscountPct", "Start", "End"]).iterrows():
        cat = "" if pd.isna(r.get("Category")) or r["Category"] == "" else r["Category"]
        sub = "" if pd.isna(r.get("Sub Category")) or r["Sub Category"] == "" else str(r.get("Sub Category", ""))
        for d in pd.date_range(r["Start"], r["End"], freq="D"):
            discount_rows.append({"DateOnly": d.date(), "Category": cat, "Sub Category": sub, "Description": r["Description"], "DiscountPct": r["DiscountPct"]})
    discount_cal = pd.DataFrame(discount_rows)
    if discount_cal.empty:
        discount_cal = pd.DataFrame(columns=["DateOnly", "Category", "Sub Category", "Description", "DiscountPct"])

    # Merge products for category and cost
    trans_prod = trans.merge(products, on="Product ID", how="left")
    trans_prod["Cost"] = trans_prod["Production Cost"] * trans_prod["Quantity"]
    trans_prod["Margin"] = trans_prod["Line Total"] - trans_prod["Cost"]
    trans_prod["DateOnly"] = trans_prod["Date"].dt.date
    trans_prod["_Cat"] = trans_prod["Category"].fillna("")
    trans_prod["_Sub"] = trans_prod["Sub Category"].fillna("")

    # Match category-specific campaigns first
    discount_cal["_Cat"] = discount_cal["Category"]
    discount_cal["_Sub"] = discount_cal["Sub Category"]
    trans_prod = trans_prod.merge(
        discount_cal[discount_cal["_Cat"] != ""][["DateOnly", "_Cat", "_Sub", "Description", "DiscountPct"]].drop_duplicates(subset=["DateOnly", "_Cat", "_Sub"], keep="first"),
        on=["DateOnly", "_Cat", "_Sub"],
        how="left",
        suffixes=("", "_campaign"),
    )
    trans_prod["Discount_Desc"] = trans_prod["Description"].fillna("No campaign")
    trans_prod["Discount_Pct"] = trans_prod["DiscountPct"].fillna(0)
    # Fill store-wide (blank category) where we still have no campaign
    store_wide = discount_cal[discount_cal["_Cat"] == ""].drop_duplicates(subset=["DateOnly"], keep="first")[["DateOnly", "Description", "DiscountPct"]]
    store_wide = store_wide.rename(columns={"Description": "Desc_sw", "DiscountPct": "Pct_sw"})
    trans_prod = trans_prod.merge(store_wide, on="DateOnly", how="left")
    no_campaign_mask = trans_prod["Discount_Desc"] == "No campaign"
    trans_prod.loc[no_campaign_mask, "Discount_Desc"] = trans_prod.loc[no_campaign_mask, "Desc_sw"].fillna("No campaign")
    trans_prod.loc[no_campaign_mask & trans_prod["Desc_sw"].notna(), "Discount_Pct"] = trans_prod.loc[no_campaign_mask & trans_prod["Desc_sw"].notna(), "Pct_sw"]
    trans_prod = trans_prod.drop(columns=["_Cat", "_Sub", "Description", "Desc_sw", "Pct_sw"], errors="ignore")

    # Rate-based baseline: compare revenue/margin PER DAY (so short campaigns are comparable)
    trans_prod["Has_Discount"] = trans_prod["Discount_Pct"] > 0
    by_campaign = trans_prod.groupby("Discount_Desc").agg(
        Revenue=("Line Total", "sum"),
        Units=("Quantity", "sum"),
        Margin=("Margin", "sum"),
        N_Days=("DateOnly", "nunique"),
        Avg_Discount=("Discount_Pct", "mean"),
    ).reset_index()
    by_campaign["Revenue_per_Day"] = by_campaign["Revenue"] / by_campaign["N_Days"].clip(lower=1)
    by_campaign["Units_per_Day"] = by_campaign["Units"] / by_campaign["N_Days"].clip(lower=1)
    by_campaign["Margin_per_Day"] = by_campaign["Margin"] / by_campaign["N_Days"].clip(lower=1)
    by_campaign["Margin_Rate"] = np.where(by_campaign["Revenue"] > 0, by_campaign["Margin"] / by_campaign["Revenue"], 0)

    no_campaign = by_campaign[by_campaign["Discount_Desc"] == "No campaign"]
    if len(no_campaign) > 0:
        baseline = no_campaign.iloc[0]
        base_rev_per_day = baseline["Revenue_per_Day"]
        base_units_per_day = baseline["Units_per_Day"]
        base_margin_rate = baseline["Margin_Rate"]
    else:
        base_rev_per_day = by_campaign["Revenue"].sum() / by_campaign["N_Days"].sum() if by_campaign["N_Days"].sum() > 0 else 0
        base_units_per_day = by_campaign["Units"].sum() / by_campaign["N_Days"].sum() if by_campaign["N_Days"].sum() > 0 else 0
        base_margin_rate = (by_campaign["Margin"].sum() / by_campaign["Revenue"].sum()) if by_campaign["Revenue"].sum() > 0 else 0

    by_campaign = by_campaign[by_campaign["Discount_Desc"] != "No campaign"].copy()
    by_campaign["Revenue_Uplift"] = (by_campaign["Revenue_per_Day"] - base_rev_per_day) / base_rev_per_day if base_rev_per_day else 0
    by_campaign["Units_Uplift"] = (by_campaign["Units_per_Day"] - base_units_per_day) / base_units_per_day if base_units_per_day else 0
    by_campaign["Margin_Drop_Pct"] = (base_margin_rate - by_campaign["Margin_Rate"]) / base_margin_rate if base_margin_rate else 0

    # Classify: Profitable = positive uplift and margin; Margin-killer = margin rate much worse; else Volume-only
    def classify(row):
        if row["Margin"] > 0 and row["Revenue_Uplift"] > 0:
            return "Profitable"
        if row["Margin_Rate"] < 0 or (base_margin_rate > 0 and row["Margin_Drop_Pct"] > 0.5):
            return "Margin-killer"
        return "Volume-only"

    by_campaign["Classification"] = by_campaign.apply(classify, axis=1)
    by_campaign["Recommendation"] = by_campaign["Classification"].map({
        "Profitable": "Keep",
        "Volume-only": "Tweak (reduce discount or target)",
        "Margin-killer": "Drop or significantly reduce",
    })

    report_discount = by_campaign[[
        "Discount_Desc", "Avg_Discount", "Revenue", "Units", "Margin", "N_Days",
        "Revenue_per_Day", "Margin_Rate", "Revenue_Uplift", "Units_Uplift", "Margin_Drop_Pct",
        "Classification", "Recommendation",
    ]].sort_values("Avg_Discount", ascending=False)

    report_discount.to_csv(OUT_DIR / "2_discount_effectiveness.csv", index=False)
    print(f"\n[2] Discount effectiveness saved: {OUT_DIR / '2_discount_effectiveness.csv'}")
    return report_discount


# ============== 3. FASHION SEASONALITY & COLLECTION LAUNCH ==============

def analyze_seasonality_and_collections(trans, products, discounts, stores):
    """
    Season and collection-drop flags (SS, FW, Holiday, etc.). Which categories/regions respond to new collections; inventory implications.
    """
    trans = trans.merge(products[["Product ID", "Category", "Sub Category"]], on="Product ID", how="left")
    trans = trans.merge(stores[["Store ID", "Country"]], on="Store ID", how="left")

    df = trans.copy()
    df["Date"] = pd.to_datetime(df["Date"])
    df["Month"] = df["Date"].dt.month
    df["Year"] = df["Date"].dt.year

    def season(month):
        if month in (3, 4, 5):
            return "Spring/Summer"
        if month in (6, 7, 8):
            return "Summer"
        if month in (9, 10, 11):
            return "Fall/Winter"
        if month in (12, 1, 2):
            return "Winter/Holiday"
        return "Other"

    df["Season"] = df["Month"].apply(season)
    # Collection drop: align with discount campaigns (Early Spring, Fall Launch, Holiday)
    df["Collection_Drop"] = "Regular"
    df.loc[df["Month"].isin([3, 4]), "Collection_Drop"] = "Early Spring"
    df.loc[df["Month"].isin([5]), "Collection_Drop"] = "Mid-Spring"
    df.loc[df["Month"].isin([9]), "Collection_Drop"] = "Fall Launch"
    df.loc[df["Month"].isin([10]), "Collection_Drop"] = "Autumn Essentials"
    df.loc[df["Month"].isin([11]), "Collection_Drop"] = "Black Friday"
    df.loc[df["Month"].isin([12]), "Collection_Drop"] = "Holiday"

    # Response by category and region
    cat_season = df.groupby(["Category", "Season"]).agg(Revenue=("Line Total", "sum"), Units=("Quantity", "sum")).reset_index()
    region_season = df.groupby(["Country", "Season"]).agg(Revenue=("Line Total", "sum"), Units=("Quantity", "sum")).reset_index()
    cat_drop = df.groupby(["Category", "Collection_Drop"]).agg(Revenue=("Line Total", "sum"), Units=("Quantity", "sum")).reset_index()
    region_drop = df.groupby(["Country", "Collection_Drop"]).agg(Revenue=("Line Total", "sum"), Units=("Quantity", "sum")).reset_index()

    # Top categories per season
    cat_season["Season_Share"] = cat_season.groupby("Season")["Revenue"].transform(lambda x: x / x.sum())
    region_season["Season_Share"] = region_season.groupby("Season")["Revenue"].transform(lambda x: x / x.sum())

    cat_season.to_csv(OUT_DIR / "3a_season_by_category.csv", index=False)
    region_season.to_csv(OUT_DIR / "3b_season_by_region.csv", index=False)
    cat_drop.to_csv(OUT_DIR / "3c_collection_drop_by_category.csv", index=False)
    region_drop.to_csv(OUT_DIR / "3d_collection_drop_by_region.csv", index=False)

    # Inventory planning: which category+region to stock more in which season
    pivot_cat = cat_drop.pivot_table(index="Category", columns="Collection_Drop", values="Revenue", aggfunc="sum", fill_value=0)
    pivot_cat.to_csv(OUT_DIR / "3e_inventory_planning_category_drop.csv")
    print(f"\n[3] Seasonality & collections saved: output/3a–3e")
    return df, cat_season, region_season, cat_drop, region_drop


# ============== 4. CROSS-SELL / OUTFIT BUNDLING ==============

def analyze_cross_sell_bundling(trans, products, stores):
    """
    Products frequently bought together (e.g. jacket + jeans + accessories). Bundle ideas by region/segment; estimate revenue lift.
    """
    from itertools import combinations
    # Invoice-level: unique (Invoice, Store, Product) and revenue per invoice
    inv_revenue = trans.groupby(["Invoice ID", "Store ID"])["Line Total"].sum().reset_index()
    inv_revenue = inv_revenue.rename(columns={"Line Total": "Revenue"})
    inv_revenue = inv_revenue.merge(stores[["Store ID", "Country"]], on="Store ID", how="left")
    trans_inv = trans[["Invoice ID", "Store ID", "Product ID"]].drop_duplicates()
    trans_inv = trans_inv.merge(inv_revenue, on=["Invoice ID", "Store ID"], how="left")
    # For each invoice, generate product pairs; sample invoices if too many for speed
    n_inv = trans_inv.groupby(["Invoice ID", "Store ID"]).ngroups
    use_inv = trans_inv
    if n_inv > 80_000:
        inv_sample = trans_inv[["Invoice ID", "Store ID"]].drop_duplicates().sample(n=80_000, random_state=42)
        use_inv = trans_inv.merge(inv_sample, on=["Invoice ID", "Store ID"], how="inner")
    pairs_rows = []
    for (inv, sid), grp in use_inv.groupby(["Invoice ID", "Store ID"]):
        ids = grp["Product ID"].unique()
        if len(ids) < 2:
            continue
        rev = grp["Revenue"].iloc[0]
        country = grp["Country"].iloc[0]
        for a, b in combinations(sorted(ids), 2):
            pairs_rows.append({"Product_A": int(a), "Product_B": int(b), "Revenue": rev, "Country": country})
    if not pairs_rows:
        pairs_df = pd.DataFrame(columns=["Product_A", "Product_B", "Count", "Country", "Avg_Revenue"])
    else:
        pairs_df = pd.DataFrame(pairs_rows).groupby(["Product_A", "Product_B", "Country"]).agg(
            Count=("Revenue", "count"),
            Avg_Revenue=("Revenue", "mean"),
        ).reset_index()
        pairs_df = pairs_df.sort_values("Count", ascending=False)

    # Merge product categories for readability
    prod_names = products[["Product ID", "Category", "Sub Category"]].drop_duplicates("Product ID")
    pairs_df = pairs_df.merge(prod_names, left_on="Product_A", right_on="Product ID", how="left")
    pairs_df = pairs_df.rename(columns={"Category": "Cat_A", "Sub Category": "Sub_A"}).drop(columns=["Product ID"], errors="ignore")
    pairs_df = pairs_df.merge(prod_names, left_on="Product_B", right_on="Product ID", how="left")
    pairs_df = pairs_df.rename(columns={"Category": "Cat_B", "Sub Category": "Sub_B"}).drop(columns=["Product ID"], errors="ignore")

    # Bundle ideas: exclude negative-revenue pairs; top by Count then by positive revenue lift
    pairs_df = pairs_df[pairs_df["Avg_Revenue"] > 0].copy()
    top_pairs = pairs_df.head(200).copy()
    top_pairs["Bundle_Idea"] = "Bundle: " + top_pairs["Cat_A"].astype(str) + " + " + top_pairs["Cat_B"].astype(str)
    # Revenue lift: assume 5% uplift if we promote bundle (placeholder)
    top_pairs["Estimated_Bundle_Uplift_Pct"] = 0.05
    top_pairs["Estimated_Revenue_Lift"] = top_pairs["Avg_Revenue"] * top_pairs["Count"] * 0.05

    report_bundle = top_pairs[[
        "Product_A", "Product_B", "Cat_A", "Sub_A", "Cat_B", "Sub_B",
        "Country", "Count", "Avg_Revenue", "Bundle_Idea",
        "Estimated_Bundle_Uplift_Pct", "Estimated_Revenue_Lift",
    ]]
    report_bundle.to_csv(OUT_DIR / "4_cross_sell_bundle_ideas.csv", index=False)
    print(f"\n[4] Cross-sell/bundle ideas saved: {OUT_DIR / '4_cross_sell_bundle_ideas.csv'}")
    return report_bundle


# ============== RUN ALL ==============

def main():
    stores, employees, products, discounts, trans = load_all()
    analyze_store_manager_performance(stores, employees, products, trans)
    analyze_discount_effectiveness(products, discounts, trans)
    analyze_seasonality_and_collections(trans, products, discounts, stores)
    analyze_cross_sell_bundling(trans, products, stores)
    print("\nAll analyses complete. Check the 'output' folder.")


if __name__ == "__main__":
    main()
