"""Step 3: compare benchmarks, performance distributions and underperforming groups."""

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

folder = Path(__file__).resolve().parent
output = folder / "output"
data = pd.read_csv(output / "features.csv")
plt.rcParams.update({"figure.dpi": 120, "axes.spines.top": False, "axes.spines.right": False})
benchmarks = ["twap", "vwap", "window_open", "window_close", "daily_open", "daily_close"]

# Equal-order averages and value-weighted performance answer different questions.
summary = []
for benchmark in benchmarks:
    bp = data[f"{benchmark}_bps"]
    profit = data[f"{benchmark}_profit"].sum()
    summary.append({
        "benchmark": benchmark, "orders": len(data), "profit_cny": profit,
        "weighted_bps": 10000 * profit / data["dealValue"].sum(),
        "mean_bps": bp.mean(), "median_bps": bp.median(), "std_bps": bp.std(),
        "p01_bps": bp.quantile(.01), "p05_bps": bp.quantile(.05), "p95_bps": bp.quantile(.95),
        "positive_rate": (bp > 0).mean(), "below_minus50_rate": (bp < -50).mean(),
        "worst5_mean_bps": bp[bp <= bp.quantile(.05)].mean(),
    })
summary = pd.DataFrame(summary)
summary.to_csv(output / "benchmark_summary.csv", index=False)
data.loc[data["low_vwap"]].to_csv(output / "low_vwap_orders.csv", index=False, float_format="%.10g")
data.loc[data["low_twap"]].to_csv(output / "low_twap_orders.csv", index=False, float_format="%.10g")

# Bin each dimension separately. Counts and within-group bad-order rates stay together.
dimensions = ["session", "price_bucket", "volume_bucket", "notional_bucket", "side_label", "trader_type", "board"]
tables = []
for dimension in dimensions:
    grouped = data.groupby(dimension, observed=True, dropna=False).agg(
        orders=("order_id", "size"), executed_value=("dealValue", "sum"),
        vwap_profit=("vwap_profit", "sum"), twap_profit=("twap_profit", "sum"),
        mean_vwap_bps=("vwap_bps", "mean"), median_vwap_bps=("vwap_bps", "median"),
        mean_twap_bps=("twap_bps", "mean"), low_vwap_count=("low_vwap", "sum"),
        low_vwap_rate=("low_vwap", "mean"), low_twap_rate=("low_twap", "mean"),
    )
    grouped["weighted_vwap_bps"] = 10000 * grouped["vwap_profit"] / grouped["executed_value"]
    grouped["weighted_twap_bps"] = 10000 * grouped["twap_profit"] / grouped["executed_value"]
    grouped.index.name = "bucket"
    grouped = grouped.reset_index()
    grouped.insert(0, "dimension", dimension)
    tables.append(grouped)
groups = pd.concat(tables, ignore_index=True)
groups.to_csv(output / "bucket_summary.csv", index=False)

# Compare bad orders with the remaining orders, including sample sizes.
comparison_features = ["planned_minutes", "planned_notional", "directional_return_bp", "minute_vol_bp", "mean_minute_range_bp", "participation_rate", "fill_ratio", "cancel_ratio", "partial_cancel_ratio"]
comparison = data.groupby("low_vwap")[comparison_features].agg(["mean", "median"])
comparison.columns = [f"{name}_{stat}" for name, stat in comparison.columns]
comparison.insert(0, "orders", data.groupby("low_vwap").size())
comparison.to_csv(output / "underperformance_comparison.csv")
correlations = data[comparison_features + ["vwap_bps", "twap_bps"]].corr(method="spearman")
correlations.to_csv(output / "spearman_correlations.csv")
pd.crosstab(data["low_twap"], data["low_vwap"] ).to_csv(output / "benchmark_bad_order_overlap.csv")

# All statistics use the full sample. Only this histogram zooms to the central 99%.
lower, upper = np.quantile(data[["twap_bps", "vwap_bps"]].to_numpy(), [.005, .995])
fig, ax = plt.subplots(figsize=(9, 5))
ax.hist(data["twap_bps"], bins=80, range=(lower, upper), alpha=.55, label="TWAP")
ax.hist(data["vwap_bps"], bins=80, range=(lower, upper), alpha=.55, label="VWAP")
ax.axvline(-50, color="black", linestyle="--", label="-50 bp")
ax.set(xlabel="Performance (bp; positive is better)", ylabel="Orders", title="Execution performance | central 99% displayed")
ax.legend()
fig.tight_layout()
fig.savefig(output / "performance_distribution.png")
plt.close(fig)

fig, ax = plt.subplots(figsize=(9, 5))
summary.set_index("benchmark")[["mean_bps", "weighted_bps"]].plot.bar(ax=ax)
ax.axhline(0, color="black", linewidth=.8)
ax.set(ylabel="Performance (bp)", xlabel="", title="Benchmark choice and order weighting")
ax.tick_params(axis="x", rotation=25)
fig.tight_layout()
fig.savefig(output / "benchmark_comparison.png")
plt.close(fig)

fig, axes = plt.subplots(2, 2, figsize=(12, 8))
for ax, dimension in zip(axes.flat, ["session", "price_bucket", "side_label", "trader_type"]):
    table = groups.loc[groups["dimension"] == dimension].copy()
    if dimension == "price_bucket":
        table = table.set_index("bucket").reindex(["0-5", "5-10", "10-20", "20-50", "50-100", ">100"]).dropna().reset_index()
    ax.bar(table["bucket"], 100 * table["low_vwap_rate"])
    ax.set(title=dimension.replace("_", " ").title(), ylabel="VWAP below -50 bp (%)")
    ax.tick_params(axis="x", rotation=25)
fig.suptitle("Underperformance rates within each group")
fig.tight_layout()
fig.savefig(output / "bucket_underperformance.png")
plt.close(fig)

# Hourly-pattern chart uses explicit planned-start buckets, not execution timestamps.
session = groups.loc[groups["dimension"] == "session"].set_index("bucket")
fig, ax = plt.subplots(figsize=(9, 5))
session[["weighted_twap_bps", "weighted_vwap_bps"]].plot.bar(ax=ax)
ax.axhline(0, color="black", linewidth=.8)
ax.set(xlabel="Planned start time", ylabel="Value-weighted performance (bp)", title="Intraday execution performance")
ax.tick_params(axis="x", rotation=25)
fig.tight_layout()
fig.savefig(output / "intraday_performance.png")
plt.close(fig)

fig, ax = plt.subplots(figsize=(9, 6))
pair = data[["twap_bps", "vwap_bps"]]
bounds = np.quantile(pair.to_numpy(), [.005, .995])
picture = ax.hexbin(pair["twap_bps"], pair["vwap_bps"], gridsize=60, bins="log", mincnt=1, extent=(*bounds, *bounds))
ax.plot(bounds, bounds, "k--", linewidth=1)
ax.set(xlim=bounds, ylim=bounds, xlabel="TWAP performance (bp)", ylabel="VWAP performance (bp)", title="Benchmark agreement | central range displayed")
fig.colorbar(picture, ax=ax, label="Orders (log color scale)")
fig.tight_layout()
fig.savefig(output / "benchmark_agreement.png")
plt.close(fig)
print("Saved benchmark summaries, seven bucket comparisons, tail diagnostics and five figures.")
