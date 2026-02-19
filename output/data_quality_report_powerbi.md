# Data quality report for Power BI
Generated: 2026-02-10 19:50

---


## 1. Dimension tables – completeness & uniqueness

### stores
- **Rows:** 35
- **Primary key:** `Store ID`
- **Duplicate keys:** 0 – OK
- **Nulls:** None – OK

### products
- **Rows:** 17,940
- **Primary key:** `Product ID`
- **Duplicate keys:** 0 – OK
- **Nulls by column:**
  - `Color`: 12,445 (69.4%)
  - `Sizes`: 2,070 (11.5%)

### customers
- **Rows:** 1,643,306
- **Primary key:** `Customer ID`
- **Duplicate keys:** 0 – OK
- **Nulls by column:**
  - `Job Title`: 584,185 (35.5%)

### employees
- **Rows:** 404
- **Primary key:** `Employee ID`
- **Duplicate keys:** 0 – OK
- **Nulls:** None – OK

### discounts
- **Rows:** 181
- **Key:** (Start, End, Category, Sub Category, Description) – not unique by design (one row per category per campaign).
- **Nulls by column:**
  - `Category`: 10
  - `Sub Category`: 10


## 2. Fact table – transactions

Loading transactions (chunked)...
- **Rows:** 6,416,827

- **Nulls by column:**
  - `Size`: 413,102 (6.4%)
  - `Color`: 4,350,783 (67.8%)

- **Grain:** One row per line item (Invoice ID + Line).
- **Duplicate (Invoice ID, Line):** 22,312 – **Fix in Power BI** (e.g. remove duplicates)


## 3. Referential integrity (for relationships in Power BI)

Fact → Dimension:
- **Store ID:** All keys exist in dimension – OK
- **Product ID:** All keys exist in dimension – OK
- **Customer ID:** All keys exist in dimension – OK
- **Employee ID:** All keys exist in dimension – OK


## 4. Validity – formats and ranges

- **Transaction Date:**
  - Null / unparseable: 0 rows
- **Quantity:** negative=0, zero=0
- **Line Total:** negative=339,627 (returns/adjustments if expected)
- **Unit Price:** negative=0
- **Discount:** outside [0,1]: 0

- **Currency:**
  - EUR: 2,549,397
  - USD: 1,687,764
  - CNY: 1,553,438
  - GBP: 626,228


## 5. Data types – Power BI

Recommended types when loading:
- **stores:** Store ID (Whole Number), Latitude/Longitude (Decimal), Number of Employees (Whole Number)
- **products:** Product ID (Whole Number), Production Cost (Decimal)
- **customers:** Customer ID (Whole Number), Date Of Birth (Date)
- **employees:** Employee ID (Whole Number), Store ID (Whole Number)
- **transactions:** Invoice ID (Text), Line (Whole Number), Date (Date/time), Unit Price, Line Total, Discount (Decimal), Store ID, Product ID, Customer ID, Employee ID (Whole Number)
- **discounts:** Start, End (Date), Discont (Decimal 0–1)


## 6. Summary and Power BI recommendations

**Actions before or in Power BI:**
1. Remove duplicate (Invoice ID, Line) in Power Query or source.
2. Negative Line Total: keep for returns; use separate measure for net revenue if needed.

**Relationship model:** stores (1) → (*) transactions [Store ID]; products (1) → (*) transactions [Product ID]; customers (1) → (*) transactions [Customer ID]; employees (1) → (*) transactions [Employee ID]. Use discounts as a separate table or merge by date/category in Power Query.
