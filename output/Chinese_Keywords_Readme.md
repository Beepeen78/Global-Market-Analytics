# Chinese keywords in the dataset

Where Chinese text appeared and how to handle it. **To clear Chinese from source CSVs**, run in project root: **`python replace_chinese_with_english.py`** (already run: stores, products, employees, customers now use English).

---

## Where Chinese appears

| Table / file | Columns / field | Example values |
|--------------|-----------------|----------------|
| **stores.csv** | Country | 中国 (China) |
| **stores.csv** | City | 上海, 北京, 广州, 深圳, 重庆 (Shanghai, Beijing, Guangzhou, Shenzhen, Chongqing) |
| **stores.csv** | Store Name | Store 上海, Store 北京, … |
| **products.csv** | Description ZH | 运动天鹅绒运动与按钮, 豪华的粉红色牛仔布和纽扣, … (Chinese product descriptions) |
| **employees.csv** | Name | 张婷, 邱桂珍, 王晨, 李瑜, 苏萍 (manager names for China stores) |
| **Analysis outputs** | Country, Store Name, Manager_Name | Same as above (e.g. 1_store_manager_performance.csv, 4_cross_sell_bundle_ideas.csv) |

---

## Option 1: Use display names in Power BI (recommended)

A mapping table with **English display names** for China stores is provided:

**File:** `output/Chinese_Display_Mapping.csv`

| Column | Use |
|--------|-----|
| Store ID | Join key to **Stores** |
| Country_Display, City_Display, Store_Name_Display | Use these in reports instead of the original columns |

**In Power BI:**

1. **Get data** → load **Chinese_Display_Mapping.csv**.
2. In **Model** view: create relationship **Stores[Store ID]** → **Chinese_Display_Mapping[Store ID]** (one-to-one or many-to-one from Stores).
3. In your visuals, use **Country_Display** instead of **Country**, and **Store_Name_Display** instead of **Store Name** for a consistent English dashboard.
4. Optional: create a **calculated column** on Stores, e.g.  
   `Country Display = RELATED( Chinese_Display_Mapping[Country_Display] )`  
   and use a similar pattern for City/Store Name, so you keep one Stores table with both original and display names.

---

## Option 2: Keep Chinese (fonts and encoding)

- **Power BI:** Uses system fonts; if your Windows has Chinese language support, 中国 and city names should display. If not, install the language pack or use the mapping table above.
- **CSV encoding:** Files are UTF-8. When loading in Power Query, ensure **Encoding** is set to **65001: Unicode (UTF-8)** so characters don’t become ? or boxes.
- **Python/visualizations:** We saw CJK font warnings; Chinese labels may render as boxes if the default font doesn’t support CJK. Data is correct; only display is affected.

---

## Option 3: Replace in source (optional)

If you prefer English everywhere in the source data:

- In **stores.csv** you could replace: 中国 → China; 上海 → Shanghai; 北京 → Beijing; 广州 → Guangzhou; 深圳 → Shenzhen; 重庆 → Chongqing; and "Store 上海" → "Store Shanghai", etc.
- Products **Description ZH** is a separate language column; you can hide it in Power BI or leave it for Chinese-language reports.
- Employee names (张婷, etc.) are person names; keep as-is or map only in a display table if needed.

---

**Summary:** For a simple English-only dashboard, load **Chinese_Display_Mapping.csv**, relate to **Stores** on Store ID, and use the `*_Display` columns in your visuals.
