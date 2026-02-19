# Power BI – Applied recommendations

Use this file to apply the data quality recommendations in Power BI (Power Query + DAX).

---

## 1. Use deduplicated transactions (recommended)

**Option A – Load the cleaned file (no Power Query change needed):**  
Import **`output/transactions_deduplicated.csv`** instead of `transactions.csv` as your Transactions table. Duplicates on (Invoice ID, Line) are already removed.

**Option B – Keep raw file and remove duplicates in Power Query:**  
In Power Query, on the **Transactions** table:

1. Select columns **Invoice ID** and **Line**.
2. **Home → Remove Rows → Remove Duplicates** (or **Table.Distinct** on those columns).

Or paste this as a new step (after loading the table):

```powerquery
// Remove duplicate (Invoice ID, Line) – keep first row
Table.Distinct(PreviousStep, {"Invoice ID", "Line"})
```

Replace `PreviousStep` with the name of the previous step (e.g. `#"Changed Type"`).

---

## 2. Set data types in Power Query

After loading each table, set types so relationships and measures work correctly.

**Stores:**  
- Store ID → Whole Number  
- Number of Employees → Whole Number  
- Latitude, Longitude → Decimal Number  

**Products:**  
- Product ID → Whole Number  
- Production Cost → Decimal Number  

**Customers:**  
- Customer ID → Whole Number  
- Date Of Birth → Date  

**Employees:**  
- Employee ID, Store ID → Whole Number  

**Transactions:**  
- Invoice ID → Text  
- Line → Whole Number  
- Date → Date/Time  
- Unit Price, Line Total, Discount → Decimal Number  
- Quantity → Whole Number  
- Store ID, Product ID, Customer ID, Employee ID → Whole Number  

**Discounts:**  
- Start, End → Date  
- Discont → Decimal Number  

---

## 3. DAX measures for revenue and returns

Negative **Line Total** = returns/adjustments. Use these measures so you can report gross revenue, returns, and net revenue.

**In your fact table (e.g. Transactions) or a dedicated measure table:**

```dax
// Net revenue (includes returns; use for P&L)
Net Revenue = SUM( Transactions[Line Total] )

// Gross revenue (sales only, excludes returns)
Gross Revenue = CALCULATE( SUM( Transactions[Line Total] ), Transactions[Line Total] >= 0 )

// Returns (negative line totals)
Returns = CALCULATE( SUM( Transactions[Line Total] ), Transactions[Line Total] < 0 )

// Optional: quantity sold (positive only)
Units Sold = SUM( Transactions[Quantity] )
```

Use **Net Revenue** for profit and totals; use **Gross Revenue** and **Returns** in reports where you want to show sales vs returns separately.

**Full DAX library:** **`output/PowerBI_Measures.dax`** – revenue, margin, store performance, discounts, time intelligence, ranking, and optional Calendar table.

---

## 4. Relationships

- **Stores** (Store ID) → **Transactions** (Store ID) – one to many  
- **Products** (Product ID) → **Transactions** (Product ID) – one to many  
- **Customers** (Customer ID) → **Transactions** (Customer ID) – one to many  
- **Employees** (Employee ID) → **Transactions** (Employee ID) – one to many  

Cardinality: One to many (*). Cross filter: Single (or Both if you need to filter stores from transactions).  
Do not create relationships on Invoice ID or Line (they are fact keys, not dimensions).

---

## 5. Currency

Transactions use **EUR, USD, CNY, GBP**. For a single-currency report:

- Add a **Currency** dimension and link to transactions (by Currency column), or  
- In Power Query, add a **Currency rate** table and a **Converted Amount** column (e.g. all to EUR) and use that in measures.

---

*Generated from data quality report. Re-run `python prepare_data_for_powerbi.py` to refresh `transactions_deduplicated.csv`.*
