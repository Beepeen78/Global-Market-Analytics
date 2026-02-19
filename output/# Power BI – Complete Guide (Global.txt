# Power BI – Complete Guide (Global Market)

End-to-end guide to build a Power BI report from the global market dataset: data load, model, DAX, and report ideas.

---

## Table of contents

1. [Overview & files](#1-overview--files)  
2. [Get data](#2-get-data)  
3. [Power Query – transform & types](#3-power-query--transform--types)  
4. [Data model & relationships](#4-data-model--relationships)  
5. [DAX measures](#5-dax-measures)  
6. [Calendar table (optional)](#6-calendar-table-optional)  
7. [Report ideas](#7-report-ideas)  
8. [Data quality & troubleshooting](#8-data-quality--troubleshooting)  
9. [Reference files](#9-reference-files)

---

## 1. Overview & files

**Dataset:** Global market fashion retail – transactions, stores, products, customers, employees, discounts.

**Folder layout:**

| Location | Use in Power BI |
|----------|------------------|
| **Project root** | `stores.csv`, `products.csv`, `customers.csv`, `employees.csv`, `discounts.csv` – dimension/support tables |
| **output/** | **`transactions_deduplicated.csv`** – fact table (use this, not raw `transactions.csv`) |
| **output/** | `PowerBI_Measures.dax` – copy-paste DAX measures |
| **output/** | Pre-built analysis tables (optional): `1_store_manager_performance.csv`, `2_discount_effectiveness.csv`, `3a`–`3e`, `4_cross_sell_bundle_ideas.csv` |
| **output/** | **`Chinese_Display_Mapping.csv`** – English display names for China stores/cities (Country 中国, Store 上海, etc.). See **Chinese_Keywords_Readme.md**. |

**Recommended flow:** Load the six main tables (Stores, Products, Customers, Employees, Discounts, **Transactions** from deduplicated file), build the model, add DAX, then build reports.

---

## 2. Get data

1. Open Power BI Desktop → **Home → Get data → Text/CSV** (or **Folder** if you prefer).
2. Load these **six** tables:

| Table name (suggested) | File to load |
|------------------------|--------------|
| **Stores** | `stores.csv` (project root) |
| **Products** | `products.csv` (project root) |
| **Customers** | `customers.csv` (project root) |
| **Employees** | `employees.csv` (project root) |
| **Discounts** | `discounts.csv` (project root) |
| **Transactions** | **`output/transactions_deduplicated.csv`** |

Use **`transactions_deduplicated.csv`** so duplicate (Invoice ID, Line) rows are already removed.  
If you must use raw `transactions.csv`, in Power Query remove duplicates on **Invoice ID** and **Line** (see [Power BI recommendations](powerbi_recommendations_applied.md)).

---

## 3. Power Query – transform & types

### 3.1 Set data types (after first load)

In Power Query, for each table set these types so the model and DAX work correctly:

**Stores**
- Store ID → **Whole Number**
- Number of Employees → **Whole Number**
- Latitude, Longitude → **Decimal Number**

**Products**
- Product ID → **Whole Number**
- Production Cost → **Decimal Number**

**Customers**
- Customer ID → **Whole Number**
- Date Of Birth → **Date**

**Employees**
- Employee ID, Store ID → **Whole Number**

**Transactions**
- Invoice ID → **Text**
- Line → **Whole Number**
- Date → **Date/Time**
- Unit Price, Line Total, Discount → **Decimal Number**
- Quantity → **Whole Number**
- Store ID, Product ID, Customer ID, Employee ID → **Whole Number**

**Discounts**
- Start, End → **Date**
- Discont → **Decimal Number** (note: column name is “Discont” in the file)

### 3.2 Optional – Cost column (for margin measures)

To use **Total Cost**, **Gross Margin**, and **Profit per Employee**:

1. In the **Transactions** query, add a column **after** the model is loaded (or in Power Query if you merge in Production Cost).
2. Easiest in the **Data model**: on the **Transactions** table, **New column**:

```dax
Cost = Transactions[Quantity] * RELATED( Products[Production Cost] )
```

This requires the **Products → Transactions** relationship to exist.

---

## 4. Data model & relationships

### 4.1 Diagram

Create these **single-direction** relationships (from dimension to fact):

| From (1) | To (*) | Column |
|----------|--------|--------|
| **Stores** | Transactions | Store ID |
| **Products** | Transactions | Product ID |
| **Customers** | Transactions | Customer ID |
| **Employees** | Transactions | Employee ID |

- **Cardinality:** One to many (\*).  
- **Cross filter:** Single (or Both for Stores if you want to filter stores by transactions).  
- **Do not** create relationships on Invoice ID or Line; they are fact keys only.

### 4.2 Optional – Calendar

For time intelligence (YTD, prior year), add a **Calendar** table and relate it to **Transactions**:

- **Calendar[Date]** (one) → **Transactions[Date]** (many).

Create the table in **Modeling → New Table** with the DAX from [Section 6](#6-calendar-table-optional).

---

## 5. DAX measures

### 5.1 Where to put measures

- Create a **Measure table** (e.g. **Measures**): **Modeling → New table** → `Measures = ROW("Placeholder", 1)` → delete the column, use the table only for measures.  
- Or add measures to the **Transactions** table.

### 5.2 Copy from PowerBI_Measures.dax

Open **`output/PowerBI_Measures.dax`** and copy the measures you need into your measure table (or Transactions). The file includes:

| Group | Measures |
|-------|----------|
| **Revenue & returns** | Net Revenue, Gross Revenue, Returns |
| **Quantity** | Units Sold, Distinct Invoices, Distinct Products Sold |
| **Cost & margin** | Total Cost, Gross Margin, Gross Margin % *(need Cost column)* |
| **Store performance** | Revenue per Employee, Profit per Employee |
| **Discounts** | Revenue with Discount, Revenue without Discount, Avg Discount % |
| **Time** | Net Revenue YTD, Net Revenue Prior Year, Net Revenue YoY % *(need Calendar)* |
| **Ranking** | Net Revenue Rank by Store, Net Revenue Rank by Country |
| **Customer** | Distinct Customers, Revenue per Customer, Avg Basket Size |
| **Format** | Net Revenue Fmt, Gross Margin % Fmt |

### 5.3 Minimum set (paste first)

```dax
Net Revenue = SUM( Transactions[Line Total] )
Gross Revenue = CALCULATE( SUM( Transactions[Line Total] ), Transactions[Line Total] >= 0 )
Returns = CALCULATE( SUM( Transactions[Line Total] ), Transactions[Line Total] < 0 )
Units Sold = SUM( Transactions[Quantity] )
Distinct Invoices = DISTINCTCOUNT( Transactions[Invoice ID] )
```

Then add **Revenue per Employee**, **Gross Margin**, etc. from **PowerBI_Measures.dax** as needed.

---

## 6. Calendar table (optional)

For **Net Revenue YTD**, **Prior Year**, and **YoY %**:

1. **Modeling → New table.**
2. Paste (adjust table name if you use **Calendar**):

```dax
Calendar =
ADDCOLUMNS(
    CALENDAR(
        DATE( YEAR( MIN( Transactions[Date] ) ), 1, 1 ),
        DATE( YEAR( MAX( Transactions[Date] ) ), 12, 31 )
    ),
    "Year",   YEAR( [Date] ),
    "Month",  MONTH( [Date] ),
    "MonthName", FORMAT( [Date], "MMMM" ),
    "Quarter", "Q" & QUARTER( [Date] ),
    "YearMonth", FORMAT( [Date], "YYYY-MM" )
)
```

3. **Modeling → Manage relationships → New:**  
   **Calendar[Date]** (One) → **Transactions[Date]** (Many).  
4. Mark **Calendar** as **Date table** (Table tools → Mark as date table → Date column = Date).

---

## 7. Report ideas

Align with the analyses already done in Python (see **output/figures/** and analysis CSVs).

### 7.1 Store & manager performance

- **Visuals:** Bar chart (Revenue per Employee by Store), box plot (Performance index by Country), scatter (Revenue vs Profit per Employee by Store).
- **Fields:** Slice by **Stores[Country]**, **Stores[Store Name]**; use measures **Net Revenue**, **Revenue per Employee**, **Profit per Employee** (and **Gross Margin** if Cost is added).
- **Optional:** Import **`1_store_manager_performance.csv`** as a pre-aggregated table and use it in a separate page (no relationships needed).

### 7.2 Discount effectiveness

- **Visuals:** Scatter (Revenue Uplift vs Margin impact by campaign), bar (Margin by campaign).
- **Fields:** Use **Revenue with Discount** vs **Revenue without Discount**; **Avg Discount %**; filter or segment by **Transactions[Discount]** (e.g. Discount > 0).
- **Optional:** Import **`2_discount_effectiveness.csv`** for a pre-calculated view.

### 7.3 Seasonality & collections

- **Visuals:** Clustered bar (Revenue by **Products[Category]** and by month/season), heatmap (Revenue by Category × period).
- **Fields:** **Calendar[MonthName]** or **YearMonth**; **Products[Category]**; **Net Revenue**, **Units Sold**.
- **Optional:** Import **`3a_season_by_category.csv`**, **`3b_season_by_region.csv`**, **`3e_inventory_planning_category_drop.csv`** for pre-built views.

### 7.4 Cross-sell / bundles

- **Visuals:** Table or bar of “top product pairs” or “top bundles by revenue lift”.
- **Optional:** Import **`4_cross_sell_bundle_ideas.csv`** and build a table/matrix (e.g. Bundle_Idea, Country, Estimated_Revenue_Lift).

### 7.5 Executive summary page

- **Cards:** Net Revenue, Gross Revenue, Returns, Units Sold, Distinct Customers.  
- **Slicers:** Date range (Calendar), Country (Stores), Category (Products).  
- **Charts:** Net Revenue by Month (line or bar), by Country (bar or map), by Category (pie or bar).

---

## 8. Data quality & troubleshooting

### 8.1 What’s already done

- **Duplicates:** Use **`transactions_deduplicated.csv`** (22,312 duplicate Invoice ID + Line rows removed). See **`powerbi_prepare_log.txt`**.
- **Referential integrity:** All Store ID, Product ID, Customer ID, Employee ID in transactions exist in their dimension tables.

### 8.2 Things to be aware of

- **Negative Line Total:** 339,627 rows (returns/adjustments). Use **Net Revenue** for P&L; use **Gross Revenue** and **Returns** when you want to show sales vs returns.
- **Currency:** Transactions use EUR, USD, CNY, GBP. For one-currency reporting, add a Currency dimension or a conversion column in Power Query and use it in measures.
- **Nulls:** Products (Color, Sizes), Customers (Job Title), Discounts (Category/Sub Category for store-wide campaigns). Use filters or “Unknown” in visuals if needed.

### 8.3 Common issues

| Issue | What to do |
|-------|------------|
| Revenue per Employee blank or wrong | Ensure **Stores** is related to **Transactions** and you’re not filtering to a non-store level; measure uses SUM(Stores[Number of Employees]). |
| Gross Margin / Total Cost wrong or error | Add **Cost** column on Transactions (`Quantity * RELATED(Products[Production Cost])`) and ensure Products → Transactions relationship exists. |
| YTD / Prior Year not working | Create **Calendar** table, relate to **Transactions[Date]**, mark as date table; use measures from **PowerBI_Measures.dax** that reference **Calendar[Date]** (e.g. TOTALYTD, SAMEPERIODLASTYEAR). |
| Too many rows / slow | Use **transactions_deduplicated.csv**; in Report view avoid showing huge detail tables (e.g. 6M rows); use aggregations or pre-aggregated tables where possible. |

Full data quality details: **`data_quality_report_powerbi.md`** and **`data_quality_summary_powerbi.csv`**.

---

## 9. Reference files

All in **`output/`** unless noted.

| File | Purpose |
|------|--------|
| **PowerBI_Complete_Guide.md** | This guide. |
| **PowerBI_Measures.dax** | Full DAX measure set – copy into Power BI. |
| **powerbi_recommendations_applied.md** | M code (duplicates, types), relationships, currency note. |
| **data_quality_report_powerbi.md** | Completeness, uniqueness, referential integrity, validity. |
| **data_quality_summary_powerbi.csv** | Key metrics (row counts, duplicate count, etc.). |
| **transactions_deduplicated.csv** | Fact table to load (deduplicated). |
| **powerbi_prepare_log.txt** | Log from last run of `prepare_data_for_powerbi.py`. |
| **Chinese_Display_Mapping.csv** | Store ID → English display names (China, Shanghai, Store Shanghai, etc.). |
| **Chinese_Keywords_Readme.md** | Where Chinese appears in the dataset and how to handle it in Power BI. |
| **1_store_manager_performance.csv** … **4_cross_sell_bundle_ideas.csv** | Pre-built analysis tables (optional for import). |
| **figures/** | Pre-built charts (reference for report design). |

**Scripts (project root):**

- **`prepare_data_for_powerbi.py`** – Regenerates **transactions_deduplicated.csv** from raw transactions.  
- **`data_quality_powerbi.py`** – Regenerates data quality report and summary CSV.

---

*End of Power BI Complete Guide.*
