# Global Market Fashion Analytics – Figures

Run from project root: `python visualizations.py` (requires: pandas, matplotlib, seaborn, networkx).

| File | Description |
|------|-------------|
| **1. Store manager performance** | |
| `1a_revenue_per_employee_by_store.png` | Bar chart: Revenue per employee by store (descending), color by Performer_Type (Over / In-line / Under). |
| `1b_performance_index_by_country.png` | Box plot: Performance_Index by country (store spread and outliers). |
| `1c_revenue_vs_profit_per_employee.png` | Scatter: Revenue vs profit per employee, color by country; extreme stores labeled. |
| **2. Discount effectiveness** | |
| `2a_uplift_vs_margin_drop.png` | Scatter: Revenue_Uplift vs Margin_Drop_Pct per campaign, color by Classification. |
| `2b_margin_by_campaign.png` | Bar chart: Margin by discount campaign, with Recommendation (Keep / Tweak / Drop) annotated. |
| **3. Seasonality & collection launches** | |
| `3a_revenue_by_category_season.png` | Clustered bar: Revenue by category and Season. |
| `3b_heatmap_season_share_country.png` | Heatmap: Season_Share by country and Season. |
| `3c_heatmap_category_collection_drop.png` | Heatmap: Revenue by Category × Collection_Drop (inventory planning). |
| **4. Cross-sell / bundling** | |
| `4a_top20_bundles_revenue_lift.png` | Horizontal bar: Top 20 bundles by Estimated_Revenue_Lift. |
| `4b_network_category_bundles.png` | Network: categories as nodes, edges weighted by pair Count. |

Note: Chinese characters in store/country names may render as boxes if the default font does not support CJK; the data is correct.
