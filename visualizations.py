"""
Global Market Fashion Analytics – Report-style visualizations.
Polished charts with formatted axes, clear titles, and consistent styling.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import seaborn as sns
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent / "output"
FIG_DIR = OUT_DIR / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

# ----- Report-style theme -----
try:
    plt.style.use("seaborn-v0_8-whitegrid")
except OSError:
    try:
        plt.style.use("seaborn-whitegrid")
    except OSError:
        pass
plt.rcParams.update({
    "figure.dpi": 150,
    "font.size": 10,
    "axes.titlesize": 12,
    "axes.labelsize": 10,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "legend.fontsize": 9,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})
PALETTE_PERFORMER = {"Over-performer": "#27ae60", "In-line": "#7f8c8d", "Under-performer": "#c0392b"}
PALETTE_CLASS = {"Profitable": "#27ae60", "Volume-only": "#f39c12", "Margin-killer": "#c0392b"}


def _fmt_millions(x, pos):
    """Format axis as millions (e.g. 1.2M)."""
    if x >= 1e6:
        return f"{x/1e6:.1f}M"
    if x >= 1e3:
        return f"{x/1e3:.0f}K"
    return f"{x:.0f}"


def _fmt_thousands(x, pos):
    """Format axis as thousands (e.g. 500K)."""
    if abs(x) >= 1e6:
        return f"{x/1e6:.1f}M"
    if abs(x) >= 1e3:
        return f"{x/1e3:.0f}K"
    return f"{x:.0f}"


# ============== 1. STORE MANAGER PERFORMANCE ==============

def plot_store_manager():
    df = pd.read_csv(OUT_DIR / "1_store_manager_performance.csv")
    df = df.sort_values("Revenue_per_Employee", ascending=False)

    # 1a. Bar: Revenue per employee by store
    fig, ax = plt.subplots(figsize=(11, 8))
    colors = [PALETTE_PERFORMER.get(t, "#7f8c8d") for t in df["Performer_Type"]]
    bars = ax.barh(df["Store Name"], df["Revenue_per_Employee"], color=colors, height=0.7, edgecolor="none")
    ax.xaxis.set_major_formatter(mtick.FuncFormatter(_fmt_millions))
    ax.set_xlabel("Revenue per employee")
    ax.set_ylabel("")
    ax.set_title("Store performance: revenue per employee", fontweight="bold")
    legend_handles = [plt.matplotlib.patches.Patch(color=c, label=l) for l, c in PALETTE_PERFORMER.items()]
    ax.legend(handles=legend_handles, loc="lower right", frameon=True)
    ax.set_xlim(left=0)
    sns.despine(left=True, bottom=False)
    plt.tight_layout()
    fig.savefig(FIG_DIR / "1a_revenue_per_employee_by_store.png", bbox_inches="tight", facecolor="white")
    plt.close()

    # 1b. Box: Performance index by country
    fig, ax = plt.subplots(figsize=(10, 5.5))
    df_box = df.copy()
    df_box["Country"] = df_box["Country"].astype(str)
    sns.boxplot(data=df_box, x="Country", y="Performance_Index", hue="Country", legend=False, ax=ax, palette="muted")
    ax.axhline(0, color="gray", linestyle="--", alpha=0.8, linewidth=1)
    ax.set_ylabel("Performance index")
    ax.set_xlabel("Country / region")
    ax.set_title("Store spread by region: performance index", fontweight="bold")
    plt.xticks(rotation=35, ha="right")
    sns.despine()
    plt.tight_layout()
    fig.savefig(FIG_DIR / "1b_performance_index_by_country.png", bbox_inches="tight", facecolor="white")
    plt.close()

    # 1c. Scatter: Revenue vs profit per employee
    fig, ax = plt.subplots(figsize=(9, 7))
    countries = df["Country"].unique()
    colors_scatter = plt.cm.tab10(np.linspace(0, 1, min(10, len(countries))))
    for i, c in enumerate(countries):
        sub = df[df["Country"] == c]
        ax.scatter(sub["Revenue_per_Employee"], sub["Profit_per_Employee"], label=c, color=colors_scatter[i % len(colors_scatter)], alpha=0.85, s=100, edgecolors="white", linewidth=0.5)
    # Label only top 2 and bottom 1 by revenue per employee
    for _, r in df.nlargest(2, "Revenue_per_Employee").iterrows():
        ax.annotate(r["Store Name"], (r["Revenue_per_Employee"], r["Profit_per_Employee"]), xytext=(8, 8), textcoords="offset points", fontsize=8, alpha=0.9)
    for _, r in df.nsmallest(1, "Revenue_per_Employee").iterrows():
        ax.annotate(r["Store Name"], (r["Revenue_per_Employee"], r["Profit_per_Employee"]), xytext=(8, 8), textcoords="offset points", fontsize=8, alpha=0.9)
    ax.xaxis.set_major_formatter(mtick.FuncFormatter(_fmt_millions))
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(_fmt_millions))
    ax.set_xlabel("Revenue per employee")
    ax.set_ylabel("Profit per employee")
    ax.set_title("Revenue vs profit per employee by store", fontweight="bold")
    ax.legend(loc="upper left", fontsize=8, frameon=True)
    ax.set_xlim(left=0)
    ax.set_ylim(bottom=0)
    sns.despine()
    plt.tight_layout()
    fig.savefig(FIG_DIR / "1c_revenue_vs_profit_per_employee.png", bbox_inches="tight", facecolor="white")
    plt.close()


# ============== 2. DISCOUNT EFFECTIVENESS ==============

def plot_discount():
    df = pd.read_csv(OUT_DIR / "2_discount_effectiveness.csv")
    if df.empty:
        return

    # 2a. Scatter: Uplift vs margin drop
    fig, ax = plt.subplots(figsize=(9, 7))
    for cls in df["Classification"].unique():
        sub = df[df["Classification"] == cls]
        color = PALETTE_CLASS.get(cls, "#7f8c8d")
        ax.scatter(sub["Revenue_Uplift"], sub["Margin_Drop_Pct"], label=cls, color=color, s=120, alpha=0.85, edgecolors="white", linewidth=0.5)
    # Short labels for campaigns (no tiny overlapping text)
    short_labels = []
    for d in df["Discount_Desc"]:
        s = d.replace(" discount during our ", " ").replace(" Sale", "").strip()
        short_labels.append(s[:28] + "…" if len(s) > 28 else s)
    for i, (_, r) in enumerate(df.iterrows()):
        ax.annotate(short_labels[i], (r["Revenue_Uplift"], r["Margin_Drop_Pct"]), xytext=(6, 6), textcoords="offset points", fontsize=7, alpha=0.9)
    ax.set_xlabel("Revenue uplift (vs baseline)")
    ax.set_ylabel("Margin drop vs baseline")
    ax.set_title("Discount effectiveness: uplift vs margin impact", fontweight="bold")
    ax.legend(frameon=True)
    ax.axhline(0, color="gray", linestyle="--", alpha=0.6)
    ax.axvline(0, color="gray", linestyle="--", alpha=0.6)
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(1.0))
    ax.xaxis.set_major_formatter(mtick.PercentFormatter(1.0))
    sns.despine()
    plt.tight_layout()
    fig.savefig(FIG_DIR / "2a_uplift_vs_margin_drop.png", bbox_inches="tight", facecolor="white")
    plt.close()

    # 2b. Bar: Margin by campaign with recommendation
    fig, ax = plt.subplots(figsize=(10, 6))
    df_bar = df.sort_values("Margin", ascending=True)
    colors_bar = [PALETTE_CLASS.get(c, "#7f8c8d") for c in df_bar["Classification"]]
    labels_short = [d.replace(" discount during our ", " ").replace(" Sale", "").strip()[:36] for d in df_bar["Discount_Desc"]]
    ax.barh(labels_short, df_bar["Margin"], color=colors_bar, height=0.65, edgecolor="none")
    ax.xaxis.set_major_formatter(mtick.FuncFormatter(_fmt_millions))
    for i, (_, r) in enumerate(df_bar.iterrows()):
        ax.text(r["Margin"] + df_bar["Margin"].max() * 0.02, i, r["Recommendation"], va="center", fontsize=8, color="#2c3e50")
    ax.set_xlabel("Total margin")
    ax.set_title("Margin by discount campaign", fontweight="bold")
    ax.set_xlim(left=0)
    sns.despine(left=True, bottom=False)
    plt.tight_layout()
    fig.savefig(FIG_DIR / "2b_margin_by_campaign.png", bbox_inches="tight", facecolor="white")
    plt.close()


# ============== 3. SEASONALITY & COLLECTION LAUNCHES ==============

def plot_seasonality():
    cat = pd.read_csv(OUT_DIR / "3a_season_by_category.csv")
    region = pd.read_csv(OUT_DIR / "3b_season_by_region.csv")
    inv = pd.read_csv(OUT_DIR / "3e_inventory_planning_category_drop.csv")
    season_order = ["Spring/Summer", "Summer", "Fall/Winter", "Winter/Holiday"]

    # 3a. Clustered bar: Revenue by category and season
    fig, ax = plt.subplots(figsize=(10, 6))
    pivot_cat = cat.pivot(index="Category", columns="Season", values="Revenue")
    pivot_cat = pivot_cat[[c for c in season_order if c in pivot_cat.columns]]
    pivot_cat.plot(kind="bar", ax=ax, width=0.75, edgecolor="none")
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(_fmt_millions))
    ax.set_ylabel("Revenue")
    ax.set_xlabel("Category")
    ax.set_title("Revenue by category and season", fontweight="bold")
    plt.xticks(rotation=0)
    ax.legend(title="Season", bbox_to_anchor=(1.02, 1), loc="upper left", frameon=True)
    sns.despine()
    plt.tight_layout()
    fig.savefig(FIG_DIR / "3a_revenue_by_category_season.png", bbox_inches="tight", facecolor="white")
    plt.close()

    # 3b. Heatmap: Season share by country and season
    pivot_region = region.pivot(index="Country", columns="Season", values="Season_Share")
    pivot_region = pivot_region[[c for c in season_order if c in pivot_region.columns]]
    fig, ax = plt.subplots(figsize=(9, 6))
    sns.heatmap(pivot_region, annot=True, fmt=".0%", cmap="YlOrRd", ax=ax, cbar_kws={"label": "Share of season revenue"}, linewidths=0.5)
    ax.set_title("Season share by country (seasonality)", fontweight="bold")
    ax.set_xlabel("")
    plt.tight_layout()
    fig.savefig(FIG_DIR / "3b_heatmap_season_share_country.png", bbox_inches="tight", facecolor="white")
    plt.close()

    # 3c. Heatmap: Revenue by category × collection drop
    inv_indexed = inv.set_index("Category")
    fig, ax = plt.subplots(figsize=(11, 4.5))
    # Format annotations as M/K
    inv_display = inv_indexed / 1e6
    sns.heatmap(inv_display, annot=True, fmt=".1f", cmap="Blues", ax=ax, cbar_kws={"label": "Revenue (M)"}, linewidths=0.5)
    ax.set_title("Revenue by category and collection drop (inventory planning)", fontweight="bold")
    ax.set_xlabel("")
    plt.tight_layout()
    fig.savefig(FIG_DIR / "3c_heatmap_category_collection_drop.png", bbox_inches="tight", facecolor="white")
    plt.close()


# ============== 4. CROSS-SELL / BUNDLING ==============

def plot_cross_sell():
    df = pd.read_csv(OUT_DIR / "4_cross_sell_bundle_ideas.csv")
    if df.empty:
        return

    # 4a. Horizontal bar: Top 20 bundles by revenue lift
    df_top = df[df["Estimated_Revenue_Lift"] > 0].nlargest(20, "Estimated_Revenue_Lift")
    if df_top.empty:
        df_top = df.head(20)
    fig, ax = plt.subplots(figsize=(10, 8))
    y_pos = np.arange(len(df_top))
    labels = (df_top["Bundle_Idea"].str.replace("Bundle: ", "") + " · " + df_top["Country"]).tolist()
    bars = ax.barh(y_pos, df_top["Estimated_Revenue_Lift"], color="#3498db", height=0.7, edgecolor="none", alpha=0.9)
    ax.xaxis.set_major_formatter(mtick.FuncFormatter(_fmt_thousands))
    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels, fontsize=9)
    ax.set_xlabel("Estimated revenue lift")
    ax.set_title("Top 20 bundles by estimated revenue lift", fontweight="bold")
    ax.invert_yaxis()
    ax.set_xlim(left=0)
    sns.despine(left=True, bottom=False)
    plt.tight_layout()
    fig.savefig(FIG_DIR / "4a_top20_bundles_revenue_lift.png", bbox_inches="tight", facecolor="white")
    plt.close()

    # 4b. Network: categories as nodes, edges by count
    try:
        import networkx as nx
    except ImportError:
        return
    agg = df.groupby(["Cat_A", "Cat_B"])["Count"].sum().reset_index()
    agg = agg[(agg["Cat_A"] != agg["Cat_B"]) & (agg["Count"] > 0)]
    if agg.empty:
        return
    G = nx.from_pandas_edgelist(agg, "Cat_A", "Cat_B", edge_attr="Count", create_using=nx.Graph())
    pos = nx.spring_layout(G, k=1.8, seed=42)
    fig, ax = plt.subplots(figsize=(10, 8))
    weights = [G.edges[u, v].get("Count", 1) for u, v in G.edges()]
    max_w = max(weights) or 1
    nx.draw_networkx_nodes(G, pos, node_color="#3498db", node_size=1200, alpha=0.9, ax=ax)
    nx.draw_networkx_edges(G, pos, width=[2 + 2 * (w / max_w) for w in weights], alpha=0.5, edge_color="#7f8c8d", ax=ax)
    nx.draw_networkx_labels(G, pos, font_size=10, font_weight="bold", ax=ax)
    ax.set_title("Category co-purchase network (line thickness = pair frequency)", fontweight="bold")
    ax.axis("off")
    plt.tight_layout()
    fig.savefig(FIG_DIR / "4b_network_category_bundles.png", bbox_inches="tight", facecolor="white")
    plt.close()


def main():
    plot_store_manager()
    plot_discount()
    plot_seasonality()
    plot_cross_sell()
    print("Plots saved to:", FIG_DIR)


if __name__ == "__main__":
    main()
