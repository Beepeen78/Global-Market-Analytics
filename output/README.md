# Global Market Fashion Analytics – Output Summary

## 1. Store Manager Performance vs Store Performance  
**File:** `1_store_manager_performance.csv`

- **Controlled for:** Location (Country) and size (Number of Employees; no sqm in data so employee count is the size proxy).
- **Metrics:** Revenue, Profit, **Revenue per employee**, **Profit per employee** (no sqm, so no revenue per sqm).
- **Performance index:** Z-score of Revenue per employee **within each country** (region).
- **Performer type:** Over-performer (index > 0.5), Under-performer (index < -0.5), In-line.
- **Manager:** Store Manager name per store; performance is at store level.

Use this to compare stores and managers fairly by region and store size, and to flag over- and under-performers.

---

## 2. Discount Effectiveness & Margin Erosion  
**File:** `2_discount_effectiveness.csv`

- **Per discount campaign:** Total Revenue, Units, Margin; **Revenue uplift** and **Units uplift** vs baseline (no-campaign period); **Margin drop %** vs baseline.
- **Classification:** **Profitable** (margin > 0 and revenue uplift > 0), **Volume-only** (mainly volume, margin at risk), **Margin-killer** (margin ≤ 0).
- **Recommendation:** Keep / Tweak (reduce discount or targeting) / Drop or significantly reduce.

Use this to see which promotions drive profitable volume vs which erode margin, and to decide what to keep, tweak, or drop.

---

## 3. Fashion Seasonality & Collection Launch  
**Files:** `3a_season_by_category.csv`, `3b_season_by_region.csv`, `3c_collection_drop_by_category.csv`, `3d_collection_drop_by_region.csv`, `3e_inventory_planning_category_drop.csv`

- **Seasons:** Spring/Summer (Mar–May), Summer (Jun–Aug), Fall/Winter (Sep–Nov), Winter/Holiday (Dec–Feb).
- **Collection drops:** Early Spring, Mid-Spring, Fall Launch, Autumn Essentials, Black Friday, Holiday.
- **Content:** Revenue and units by **category** and **region** for each season and each collection drop; season share; pivot for inventory planning (category × collection drop).

Use this to see which categories and regions respond most to seasons and new collections, and to adjust inventory and assortment by season/drop.

---

## 4. Cross-sell / Outfit Bundling  
**File:** `4_cross_sell_bundle_ideas.csv`

- **Method:** Product pairs frequently bought together in the same transaction (from a large sample of invoices).
- **Output:** Top pairs by count, with Product IDs, categories/subcategories, **Country**, **Bundle idea** (category A + category B), **Estimated bundle uplift %** (e.g. 5% placeholder), **Estimated revenue lift**.

Use this to design outfit-style bundles and promotions by region/customer segment and to prioritize which pairs to push.

---

**How to run:** From the project folder, run `python analysis.py`. Ensure `requirements.txt` is installed. Full run on ~6.4M transactions takes a few minutes; cross-sell uses up to 80k invoices for speed.
