"""Analyze e-commerce orders and write reusable summary tables and charts."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data" / "raw" / "ecommerce_orders.csv"
OUT = ROOT / "reports"
REQUIRED = ["OrderID", "OrderDate", "CustomerID", "Product", "Category", "Quantity", "UnitPrice", "Region", "Channel"]


def save_csv(frame: pd.DataFrame, name: str) -> None:
    frame.to_csv(OUT / name, index=False)


def main() -> None:
    if not INPUT.exists():
        raise FileNotFoundError(f"Input not found: {INPUT}. Run src/generate_sample_data.py or add your CSV.")
    OUT.mkdir(parents=True, exist_ok=True)
    raw = pd.read_csv(INPUT)
    missing_columns = sorted(set(REQUIRED) - set(raw.columns))
    if missing_columns:
        raise ValueError(f"Input is missing required columns: {', '.join(missing_columns)}")

    data = raw.copy()
    data["OrderDate"] = pd.to_datetime(data["OrderDate"], errors="coerce")
    data["Quantity"] = pd.to_numeric(data["Quantity"], errors="coerce")
    data["UnitPrice"] = pd.to_numeric(data["UnitPrice"], errors="coerce")
    valid = data[REQUIRED].notna().all(axis=1) & data["Quantity"].gt(0) & data["UnitPrice"].ge(0)
    dropped = int((~valid).sum())
    data = data.loc[valid].copy()
    if data.empty:
        raise ValueError("No valid rows remain after cleaning.")

    data["Revenue"] = (data["Quantity"] * data["UnitPrice"]).round(2)
    data["Year"] = data["OrderDate"].dt.year
    data["Quarter"] = data["OrderDate"].dt.to_period("Q").astype(str)
    data["Month"] = data["OrderDate"].dt.to_period("M").astype(str)
    data["MonthName"] = data["OrderDate"].dt.month_name()
    data["DayOfWeek"] = data["OrderDate"].dt.day_name()
    data["IsWeekend"] = data["OrderDate"].dt.dayofweek.ge(5)

    snapshot = data["OrderDate"].max()
    customers = data.groupby("CustomerID").agg(
        FirstOrder=("OrderDate", "min"), LastOrder=("OrderDate", "max"),
        Frequency=("OrderID", "nunique"), Monetary=("Revenue", "sum"),
        Units=("Quantity", "sum"),
    ).reset_index()
    customers["RecencyDays"] = (snapshot - customers["LastOrder"]).dt.days
    # Rank-based tiers remain usable when revenue values are tied.
    customers["ValueTier"] = pd.qcut(
        customers["Monetary"].rank(method="first"), q=3,
        labels=["Low", "Mid", "High"],
    ).astype(str)
    customers["ActivityStatus"] = pd.cut(
        customers["RecencyDays"], bins=[-1, 90, 180, float("inf")],
        labels=["Active", "At Risk", "Inactive"],
    ).astype(str)
    data = data.merge(customers[["CustomerID", "ValueTier", "ActivityStatus"]], on="CustomerID", how="left")

    monthly = data.groupby("Month", as_index=False).agg(
        Revenue=("Revenue", "sum"), Orders=("OrderID", "nunique"), Customers=("CustomerID", "nunique"), Units=("Quantity", "sum")
    ).sort_values("Month")
    monthly["MoMRevenueChangePct"] = (monthly["Revenue"].pct_change() * 100).round(2)
    monthly["YoYRevenueChangePct"] = (monthly["Revenue"].pct_change(12) * 100).round(2)
    quarterly = data.groupby("Quarter", as_index=False).agg(Revenue=("Revenue", "sum"), Orders=("OrderID", "nunique"), Customers=("CustomerID", "nunique")).sort_values("Quarter")
    quarterly["QoQRevenueChangePct"] = (quarterly["Revenue"].pct_change() * 100).round(2)
    summaries = {
        "pivot_category.csv": data.groupby("Category", as_index=False).agg(Revenue=("Revenue", "sum"), Orders=("OrderID", "nunique"), Units=("Quantity", "sum"), Customers=("CustomerID", "nunique")).sort_values("Revenue", ascending=False),
        "pivot_region.csv": data.groupby("Region", as_index=False).agg(Revenue=("Revenue", "sum"), Orders=("OrderID", "nunique"), Customers=("CustomerID", "nunique")).sort_values("Revenue", ascending=False),
        "pivot_channel.csv": data.groupby("Channel", as_index=False).agg(Revenue=("Revenue", "sum"), Orders=("OrderID", "nunique"), Customers=("CustomerID", "nunique")).sort_values("Revenue", ascending=False),
        "pivot_customer_tier.csv": data.groupby("ValueTier", as_index=False, observed=False).agg(Revenue=("Revenue", "sum"), Orders=("OrderID", "nunique"), Customers=("CustomerID", "nunique")).sort_values("Revenue", ascending=False),
        "pivot_activity_status.csv": customers.groupby("ActivityStatus", as_index=False, observed=False).agg(Customers=("CustomerID", "nunique"), Revenue=("Monetary", "sum"), AvgRecencyDays=("RecencyDays", "mean")),
        "pivot_month_weekday.csv": data.pivot_table(index="MonthName", columns="DayOfWeek", values="Revenue", aggfunc="sum", fill_value=0).reindex(columns=["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]).reset_index(),
    }
    save_csv(data.sort_values("OrderDate"), "featured_orders.csv")
    save_csv(customers.sort_values("Monetary", ascending=False), "customer_metrics.csv")
    save_csv(monthly, "monthly_trends.csv")
    save_csv(quarterly, "quarterly_trends.csv")
    for name, frame in summaries.items():
        save_csv(frame, name)

    monthly["MonthDate"] = pd.to_datetime(monthly["Month"])
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(monthly["MonthDate"], monthly["Revenue"], marker="o", linewidth=2, color="#2463A6")
    ax.set(title="Monthly Revenue Trend", xlabel="Month", ylabel="Revenue (dataset currency)")
    ax.grid(axis="y", alpha=0.25)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(OUT / "monthly_revenue.png", dpi=160)
    plt.close(fig)

    tier_revenue = customers.groupby("ValueTier", observed=False)["Monetary"].sum().reindex(["Low", "Mid", "High"])
    fig, ax = plt.subplots(figsize=(7, 5))
    tier_revenue.plot(kind="bar", ax=ax, color=["#9BB7D4", "#5482B4", "#173F6B"])
    ax.set(title="Customer Revenue by Value Tier", xlabel="Customer value tier", ylabel="Revenue (dataset currency)")
    ax.tick_params(axis="x", rotation=0)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(OUT / "customer_tier_revenue.png", dpi=160)
    plt.close(fig)

    total = data["Revenue"].sum()
    top_category = summaries["pivot_category.csv"].iloc[0]
    top_region = summaries["pivot_region.csv"].iloc[0]
    top_channel = summaries["pivot_channel.csv"].iloc[0]
    high_customers = customers[customers["ValueTier"].eq("High")]
    inactive = customers[customers["ActivityStatus"].eq("Inactive")]
    latest = monthly.iloc[-1]
    previous = monthly.iloc[-2] if len(monthly) > 1 else None
    trend_line = "There is only one month of data, so month-over-month direction is unavailable."
    if previous is not None:
        change = latest["MoMRevenueChangePct"]
        trend_line = f"Latest month revenue was {latest['Revenue']:,.2f}; month-over-month change was {change:.1f}%" if pd.notna(change) else f"Latest month revenue was {latest['Revenue']:,.2f}; month-over-month change is unavailable."

    text = [
        "CUSTOMER CHURN & SALES TREND ANALYSIS — SUMMARY",
        "=" * 54,
        f"Dataset period: {data['OrderDate'].min():%Y-%m-%d} to {snapshot:%Y-%m-%d}",
        f"Valid order rows: {len(data):,} | Excluded rows: {dropped:,} | Customers: {customers['CustomerID'].nunique():,}",
        f"Total observed revenue: {total:,.2f} (input currency)",
        f"Top category: {top_category['Category']} ({top_category['Revenue']:,.2f} revenue).",
        f"Top region: {top_region['Region']} ({top_region['Revenue']:,.2f} revenue).",
        f"Top channel: {top_channel['Channel']} ({top_channel['Revenue']:,.2f} revenue).",
        f"High-value tier: {len(high_customers)} customers, {high_customers['Monetary'].sum():,.2f} observed revenue.",
        f"Inactive proxy: {len(inactive)} customers ({len(inactive) / max(len(customers), 1):.1%}); last order was over 180 days before the dataset's final order date.",
        trend_line + ".",
        "",
        "ACTIONABLE RECOMMENDATIONS",
        "1. Protect high-value customers with useful loyalty benefits and early support; track repeat purchase rate and revenue from this group.",
        f"2. Test a focused re-engagement offer for the {len(inactive)} inactive customers, then compare return rate and campaign cost with a holdout group.",
        f"3. Review inventory and campaign placement for {top_category['Category']}, the highest-revenue category, while checking margin and stock availability.",
        f"4. Use {top_region['Region']} as a region to study for successful products and messaging; validate demand before expanding spend elsewhere.",
        f"5. Investigate monthly peaks and dips in monthly_trends.csv; coordinate promotions with inventory and measure results against the prior month and same month last year.",
        "",
        "Interpretation: these are descriptive findings from the supplied dataset. Inactivity is a simple rule-based proxy, not a prediction. For the included fictional sample, do not treat the findings as real business facts.",
    ]
    (OUT / "recommendations.txt").write_text("\n".join(text), encoding="utf-8")
    print(f"Analysis complete. Reports saved to: {OUT}")


if __name__ == "__main__":
    main()
