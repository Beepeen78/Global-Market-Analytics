# Review: Dataset & Preprocessing vs Visual Outputs

## Executive summary

| Area | Dataset / logic | Verdict | Issues |
|------|-----------------|--------|--------|
| **1. Store manager performance** | Solid | OK with caveats | Currency mix possible; China scale dominates; profit margin very high in data. |
| **2. Discount effectiveness** | Flawed | **Fix needed** | Baseline comparison is wrong → all uplifts ~ -99%; classification never "Profitable". |
| **3. Seasonality & collections** | Solid | OK | Season/share logic correct; outputs consistent. |
| **4. Cross-sell / bundling** | Partial | **Improve** | Negative revenue bundles; Count=2 for many pairs; top 20 can show loss-making pairs. |

---

## 1. Store manager performance

### What the output shows
- Revenue and profit per employee by store; performance index (z-score within country); over / in-line / under-performers.
- China stores (e.g. 上海, 广州) have **much higher** revenue and profit than others (e.g. 上海 ~132M revenue vs Berlin ~10.8M).

### Dataset / preprocessing check
- **Profit** = `Line Total - Production Cost * Quantity`. Logic is correct.
- **Performance_Index** = z-score of Revenue_per_Employee **within Country**. So China vs Germany comparison is not done; only within-country rank. That is correct for “controlling for region.”
- **Potential issues:**
  - **Currency:** Transactions have a `Currency` column; we never normalize. If some stores/regions use different currencies (e.g. CNY vs USD), revenue and profit are mixed. Sample showed USD only; worth checking full data.
  - **Scale:** If China truly has far more transactions in the dataset, then higher revenue is expected. No bug, but store size is only proxied by **Number of Employees** (no square meter), so “revenue per employee” is the right metric.
  - **Profit margin:** Very high margins (e.g. 上海 ~94%) suggest production costs in the dataset are low relative to selling price. That is a **dataset characteristic**, not a preprocessing error.

### Verdict
- Preprocessing is **correct** for the intended metrics.
- **Recommendations:** (1) If multiple currencies exist, normalize to one (e.g. USD) before summing. (2) Optionally add a note in reports that “size” is proxied by employee count only.

---

## 2. Discount effectiveness

### What the output shows
- Every campaign has **Revenue_Uplift** around **-0.99** and **Margin_Drop_Pct** around **0.99**.
- All campaigns classified as **Volume-only**; none as Profitable or Margin-killer.

### Why this happens (preprocessing flaw)
- **Baseline** = total revenue (or units/margin) over **all** “No campaign” rows.
- Campaigns run only on **short windows** (e.g. a few days per year), so campaign revenue is a **small fraction** of total revenue.
- So we’re comparing:
  - **Campaign:** e.g. 1.9M (Black Friday) or 63M (Holiday)  
  - **Baseline:** total of **all** non-campaign revenue (huge)
- So **Revenue_Uplift** = (campaign_total - baseline_total) / baseline_total → always **large negative** (~ -99%).
- **Classification** requires `Revenue_Uplift > 0` for “Profitable,” so we **never** get Profitable. Logic is correct given the wrong baseline.

### What would be correct
- Compare **like-with-like**:
  - **Option A:** Revenue **per day** (or per transaction) during campaign vs during non-campaign.
  - **Option B:** Margin **rate** (margin / revenue) during campaign vs non-campaign.
  - **Option C:** Same calendar window year-over-year (e.g. Black Friday 2023 vs Black Friday 2022).

### Verdict
- **Preprocessing is not fit for purpose** for discount effectiveness.
- **Recommendation:** Redefine baseline (e.g. daily rate or margin rate) and recompute uplift; then re-run classification and visuals.

---

## 3. Seasonality & collection launches

### What the output shows
- Revenue by Category × Season; Season_Share by Country × Season; inventory heatmap Category × Collection_Drop.
- Season_Share per season sums to 1 across categories; shares are in a plausible range.

### Dataset / preprocessing check
- **Season** from month (3–5 → Spring/Summer, etc.) is consistent.
- **Collection_Drop** aligned to months (e.g. 3–4 → Early Spring, 9 → Fall Launch) is consistent.
- **Season_Share** = category (or region) revenue / total revenue in that season. Correct.

### Verdict
- **Dataset and preprocessing are sound.** No change required for correctness.

---

## 4. Cross-sell / outfit bundling

### What the output shows
- Many pairs have **Count = 2** (only two invoices in the sample).
- Some **Avg_Revenue** and **Estimated_Revenue_Lift** are **negative** (e.g. -70.25, -208.5).
- Top 20 by revenue lift can include negative-lift or zero-revenue bundles.

### Dataset / preprocessing check
- **Revenue** per pair = invoice **Line Total** for invoices containing that pair. Correct.
- **Avg_Revenue** = mean of those invoice totals. So **negative** means some invoices have **negative Line Total** (e.g. returns or adjustments). Not necessarily a code bug.
- **Estimated_Revenue_Lift** = Avg_Revenue × Count × 0.05. So negative Avg_Revenue → negative lift. Including them in “top bundles” is misleading.

### Issues
1. **Negative revenue:** Pairs with Avg_Revenue ≤ 0 should be excluded (or flagged) for “bundle ideas” and for “top 20 by revenue lift.”
2. **Low count:** Many pairs have Count = 2 (sample of 80k invoices). So “frequently bought together” is weak. Consider minimum Count (e.g. ≥ 3) or reporting Count clearly in visuals.
3. **Top 20:** Should be “Top 20 with **Estimated_Revenue_Lift > 0**” (and ideally Count ≥ threshold).

### Verdict
- **Preprocessing is mostly correct;** output **presentation** should be tightened.
- **Recommendations:** (1) Filter to Avg_Revenue > 0 (and optionally Count ≥ 3) for bundle recommendations. (2) In visuals, take top 20 by revenue lift **among** positive-lift bundles. (3) Optionally add Count to the chart (e.g. in the bar label).

---

## 5. Summary table

| # | Issue | Severity | Action |
|---|--------|----------|--------|
| 1 | Discount baseline = total no-campaign revenue → uplifts ~ -99% | High | Redefine baseline (e.g. per-day or margin rate); re-run analysis & visuals. |
| 2 | Discount classification never “Profitable” due to above | High | Fixes with #1. |
| 3 | Cross-sell: negative revenue / lift in top bundles | Medium | Filter Avg_Revenue > 0; top 20 by lift among positive-lift only. |
| 4 | Cross-sell: Count = 2 for many pairs | Low | Add min Count filter or show Count in charts. |
| 5 | Currency not normalized (if mixed) | Medium | Check Currency by store; normalize if needed. |
| 6 | No sqm (size proxy = employees only) | Low | Document only; no code change. |

---

## 6. Conclusion

- **Seasonality and store manager performance** preprocessing are **correct**; visuals match the logic. Remaining caveats are dataset (currency, scale, margins) and documentation.
- **Discount effectiveness** is **not correct** as implemented: baseline choice makes all uplifts ~ -99% and distorts classification. This should be fixed for the analysis and visuals to be meaningful.
- **Cross-sell** logic is **correct**; improving filters and “top 20” definition will make the outputs and visuals more reliable and interpretable.

---

## 7. Fixes applied (in `analysis.py`)

- **Discount effectiveness:** Baseline is now **rate-based**: revenue/margin **per day** and **margin rate** during campaign vs during No campaign. Uplift and margin drop use these rates so campaigns are comparable. Classification can now show Profitable / Margin-killer. Report includes N_Days, Revenue_per_Day, Margin_Rate.
- **Cross-sell:** Pairs with **Avg_Revenue ≤ 0** are excluded before bundle ideas and top 200, so only positive-revenue bundles appear.

Re-run `python analysis.py` then `python visualizations.py` to refresh outputs and figures.
