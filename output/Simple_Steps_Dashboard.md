# Simple steps to create a dashboard

Quick checklist to build your Global Market dashboard in Power BI.

---

## Step 1: Load data (5 tables + 1 fact)

1. Open **Power BI Desktop** → **Get data** → **Text/CSV**.
2. Load these files (use **Transform** to set types in Step 2, then **Close & Apply** for each):

   - **Stores** ← `stores.csv`
   - **Products** ← `products.csv`
   - **Customers** ← `customers.csv`
   - **Employees** ← `employees.csv`
   - **Discounts** ← `discounts.csv`
   - **Transactions** ← **`output/transactions_deduplicated.csv`**
- *(Optional)* **Chinese_Display_Mapping** ← **`output/Chinese_Display_Mapping.csv`** – use for English labels for China stores (中国, 上海, etc.). Relate to Stores on Store ID and use Country_Display / Store_Name_Display in visuals.

---

## Step 2: Set data types in Power Query

For each table, set at least:

- **Stores:** Store ID, Number of Employees = Whole Number
- **Products:** Product ID = Whole Number, Production Cost = Decimal
- **Customers:** Customer ID = Whole Number
- **Employees:** Employee ID, Store ID = Whole Number
- **Transactions:** Invoice ID = Text; Line, Quantity, Store ID, Product ID, Customer ID, Employee ID = Whole Number; Date = Date/Time; Unit Price, Line Total, Discount = Decimal; **Is_Return** = True/False (use for filtering returns)
- **Discounts:** Start, End = Date; Discont = Decimal

Then **Close & Apply** (for each query if not already).

---

## Step 3: Create relationships

In **Model** view, drag to create:

- **Stores[Store ID]** → **Transactions[Store ID]** (One to many)
- **Products[Product ID]** → **Transactions[Product ID]** (One to many)
- **Customers[Customer ID]** → **Transactions[Customer ID]** (One to many)
- **Employees[Employee ID]** → **Transactions[Employee ID]** (One to many)

---

## Step 4: Add measures

1. **Modeling** → **New table** → name it **Measures** → delete the default column.
2. Select **Measures** → **New measure** → paste each formula (one measure at a time):

```dax
Net Revenue = SUM( Transactions[Line Total] )
```

```dax
Gross Revenue = CALCULATE( SUM( Transactions[Line Total] ), Transactions[Line Total] >= 0 )
```

```dax
Returns = CALCULATE( SUM( Transactions[Line Total] ), Transactions[Line Total] < 0 )
```

```dax
Units Sold = SUM( Transactions[Quantity] )
```

```dax
Distinct Invoices = DISTINCTCOUNT( Transactions[Invoice ID] )
```

```dax
Revenue per Employee = DIVIDE( [Net Revenue], SUM( Stores[Number of Employees] ), 0 )
```

(More measures: copy from **output/PowerBI_Measures.dax**.)

---

## Step 5: Build the dashboard (Report view)

**Page 1 – Summary**

1. **Slicer:** Add **Stores[Country]** (and optionally **Stores[Store Name]**).
2. **Cards:** Drop **Net Revenue**, **Units Sold**, **Distinct Invoices**, **Revenue per Employee**.
3. **Bar chart:** Axis = **Stores[Country]** (or Store Name), Value = **Net Revenue**.
4. **Bar chart:** Axis = **Products[Category]**, Value = **Net Revenue**.

**Page 2 – Trends (optional)**

1. Create a **Calendar** table (see full guide) and relate **Calendar[Date]** → **Transactions[Date]**.
2. **Line chart:** Axis = **Calendar[MonthName]** or **YearMonth**, Value = **Net Revenue**.
3. Add **Gross Revenue** and **Returns** to the same chart or as separate cards.

**Page 3 – Stores / performance (optional)**

1. **Table:** Columns = **Stores[Store Name]**, **Stores[Country]**, **Net Revenue**, **Revenue per Employee**.
2. **Scatter:** X = **Net Revenue**, Y = **Revenue per Employee**, Legend = **Stores[Country]**.

---

## Step 6: Format and publish

- Apply a **Theme** (View → Themes).
- Set **Filters** (e.g. date range on Calendar if you added it).
- **File → Save** your .pbix.
- **Publish** to Power BI Service if you use the cloud.

---

**That’s it.** For more (Calendar, margin, discounts, troubleshooting), see **PowerBI_Complete_Guide.md**.
