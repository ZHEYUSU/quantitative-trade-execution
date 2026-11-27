"""Step 1: match each order to its trading window and calculate six benchmarks."""

from pathlib import Path
import hashlib
import json
import numpy as np
import pandas as pd
from utils import code_trans

folder = Path(__file__).resolve().parent
data_folder = folder.parent / "data"
output = folder / "output"
output.mkdir(exist_ok=True)
orders = pd.read_csv(data_folder / "quote_profit_analysis.csv.gz")
market = pd.read_csv(data_folder / "minute_kline_20250703.csv.gz")
orders.insert(0, "order_id", np.arange(1, len(orders) + 1))
market["code"] = code_trans(market["code"])
market["time"] = pd.to_datetime(market["time"])

# This dataset has one day and a complete 240-minute grid for every stock.
# Stop if a different dataset violates these assumptions; do not silently fill prices.
assert market["time"].dt.date.nunique() == 1, "Expected one trading day."
assert not market.duplicated(["code", "time"]).any(), "Duplicate stock-minute rows."
symbols = pd.Index(sorted(market["code"].unique()))
times = pd.DatetimeIndex(sorted(market["time"].unique()))
grid = pd.MultiIndex.from_product([symbols, times], names=["code", "time"])
market = market.set_index(["code", "time"]).reindex(grid)
assert not market.isna().any().any(), "Missing market bars or values."
date = times[0].strftime("%Y-%m-%d")
start = pd.to_datetime(date + " " + orders["calcStartTime"])
end = pd.to_datetime(date + " " + orders["calcEndTime"])

# A bar ending at 09:31 covers 09:30--09:31: use (start, end].
# Search all orders at once; no order-by-minute Cartesian merge is needed.
stock_index = symbols.get_indexer(orders["symbol"])
left = times.searchsorted(start, side="right")
right = times.searchsorted(end, side="right")
window_ok = (stock_index >= 0) & (right > left) & (end > start)
stock = stock_index.clip(0)
first = left.clip(0, len(times) - 1)
last = (right - 1).clip(0, len(times) - 1)
minutes = (right - left).clip(1)


def matrix(column):
    """Put the complete market grid into stock x minute arrays."""
    return market[column].to_numpy().reshape(len(symbols), len(times))


def window_sum(values):
    """Interval sum = cumulative sum at end minus cumulative sum at start."""
    cumulative = np.column_stack([np.zeros(len(symbols)), values.cumsum(axis=1)])
    return cumulative[stock, right] - cumulative[stock, left]


opening, closing = matrix("open"), matrix("close")
volume, money = matrix("volume"), matrix("money")
orders["market_minutes"] = right - left
orders["market_volume"] = window_sum(volume)
orders["market_value"] = window_sum(money)
orders["twap"] = window_sum(closing) / minutes
orders["vwap"] = orders["market_value"] / orders["market_volume"].where(orders["market_volume"] > 0)
orders["window_open"] = opening[stock, first]
orders["window_close"] = closing[stock, last]
orders["daily_open"] = opening[stock, 0]
orders["daily_close"] = closing[stock, -1]

# Within-window returns: first close / first open, then close / previous close.
# Replacing the first return excludes price moves before the order started.
returns = np.column_stack([np.zeros(len(symbols)), np.diff(np.log(closing), axis=1)])
first_return = np.log(closing[stock, first] / opening[stock, first])
return_sum = window_sum(returns) - returns[stock, first] + first_return
square_sum = window_sum(returns ** 2) - returns[stock, first] ** 2 + first_return ** 2
orders["realized_vol_bp"] = 10000 * np.sqrt(square_sum.clip(0))
orders["minute_vol_bp"] = 10000 * np.sqrt((square_sum / minutes - (return_sum / minutes) ** 2).clip(0))
orders["mean_minute_range_bp"] = 10000 * window_sum((matrix("high") - matrix("low")) / matrix("pre_close")) / minutes
orders["zero_volume_share"] = window_sum(volume == 0) / minutes
orders["upper_limit_hit"] = window_sum(np.isclose(matrix("high"), matrix("high_limit"), rtol=0, atol=1e-8)) > 0
orders["lower_limit_hit"] = window_sum(np.isclose(matrix("low"), matrix("low_limit"), rtol=0, atol=1e-8)) > 0

# Keep every original row. A missing direction or zero execution is not a bad trade.
execution = orders[["dealVolume", "dealValue"]]
conditions = [
    ~orders["side"].isin([1, -1]),
    ~np.isfinite(execution).all(axis=1),
    (orders["dealVolume"] == 0) & (orders["dealValue"] == 0),
    (orders["dealVolume"] <= 0) | (orders["dealValue"] <= 0),
    stock_index < 0,
    ~window_ok,
    orders["market_volume"] <= 0,
]
reasons = ["missing_direction", "missing_execution", "zero_execution", "invalid_execution", "missing_stock", "invalid_window", "zero_market_volume"]
orders["status"] = np.select(conditions, reasons, default="valid")
valid = orders["status"] == "valid"
orders["execution_price"] = orders["dealValue"] / orders["dealVolume"].where(orders["dealVolume"] > 0)
benchmarks = ["twap", "vwap", "window_open", "window_close", "daily_open", "daily_close"]

# The loop is over six benchmarks, not over orders; each calculation is vectorized.
# Keep the mentor's denominator (executed value) for all benchmark comparisons.
for benchmark in benchmarks:
    orders.loc[~window_ok, benchmark] = np.nan
    orders[f"{benchmark}_profit"] = (
        orders["side"] * (orders[benchmark] * orders["dealVolume"] - orders["dealValue"])
    ).where(valid)
    orders[f"{benchmark}_bps"] = 10000 * orders[f"{benchmark}_profit"] / orders["dealValue"].where(valid)

# Never leave another stock's temporary lookup values on unmatched records.
window_numbers = ["market_volume", "market_value", "realized_vol_bp", "minute_vol_bp", "mean_minute_range_bp", "zero_volume_share"]
orders.loc[~window_ok, window_numbers] = np.nan
for flag in ["upper_limit_hit", "lower_limit_hit"]:
    orders[flag] = orders[flag].astype("boolean").where(window_ok)

orders.to_csv(output / "order_metrics.csv", index=False, float_format="%.10g")
orders.loc[~valid].to_csv(output / "excluded_orders.csv", index=False, float_format="%.10g")
orders["status"].value_counts().rename_axis("status").rename("orders").to_csv(output / "data_quality.csv")
metadata = {
    "date": date, "market_rows": len(market), "market_stocks": len(symbols),
    "order_rows": len(orders), "order_stocks": orders["symbol"].nunique(),
    "unique_task_ids": orders["task_id"].nunique(), "valid_orders": int(valid.sum()),
    "valid_order_stocks": orders.loc[valid, "symbol"].nunique(),
    "overlapping_quality_flags": {name: int(condition.sum()) for name, condition in zip(reasons, conditions)},
    "interval": "(start, end]", "benchmarks": benchmarks,
    "input_sha256": {name: hashlib.sha256((data_folder / name).read_bytes()).hexdigest() for name in ["quote_profit_analysis.csv.gz", "minute_kline_20250703.csv.gz"]},
}
(output / "run_metadata.json").write_text(json.dumps(metadata, indent=2))
print(f"Prepared {len(orders):,} records; {valid.sum():,} have valid benchmark performance.")
