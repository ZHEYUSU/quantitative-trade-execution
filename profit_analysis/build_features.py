"""Step 2: build 20 economically motivated candidate features and analysis buckets."""

from pathlib import Path
import numpy as np
import pandas as pd
from utils import market_label

folder = Path(__file__).resolve().parent
output = folder / "output"
orders = pd.read_csv(output / "order_metrics.csv", dtype={"upper_limit_hit": "boolean", "lower_limit_hit": "boolean"})
data = orders.loc[orders["status"] == "valid"].copy()

# Features known at the planned start of the order.
start = pd.to_timedelta(data["calcStartTime"]).dt.total_seconds() / 60
end = pd.to_timedelta(data["calcEndTime"]).dt.total_seconds() / 60
lunch = (np.minimum(end, 13 * 60) - np.maximum(start, 11 * 60 + 30)).clip(lower=0)
data["start_minute"] = start - (9 * 60 + 30)
data["planned_minutes"] = end - start - lunch
data["planned_notional"] = data["pre_close"] * data["cfgVolume"]
data["board"] = market_label(data["symbol"])
data["board"] = data["board"].replace("", "Other")

# Market movement is adverse when prices rise for a buy or fall for a sell.
data["window_return_bp"] = 10000 * (data["window_close"] / data["window_open"] - 1)
data["directional_return_bp"] = data["side"] * data["window_return_bp"]
data["limit_hit"] = (data["upper_limit_hit"].astype(bool) | data["lower_limit_hit"].astype(bool)).astype(int)

# These execution features are observable only after trading, so they are diagnostic.
data["fill_ratio"] = data["dealVolume"] / data["cfgVolume"].where(data["cfgVolume"] > 0)
data["participation_rate"] = data["dealVolume"] / data["market_volume"]
recorded_orders = data["executed_num"] + data["canceled_num"] + data["partiallyCanceled_num"]
data["cancel_ratio"] = data["canceled_num"] / recorded_orders.where(recorded_orders > 0)
data["partial_cancel_ratio"] = data["partiallyCanceled_num"] / recorded_orders.where(recorded_orders > 0)

# Log transforms reduce the scale differences of prices, sizes and market activity.
data["log_price"] = np.log(data["pre_close"].where(data["pre_close"] > 0))
data["log_size"] = np.log(data["cfgVolume"].where(data["cfgVolume"] > 0))
data["log_market_volume"] = np.log1p(data["market_volume"])
data["log_filled_orders"] = np.log1p(data["executed_num"])

# Use broad, fixed buckets; do not tune their boundaries to the observed outcome.
data["session"] = pd.cut(start, [570, 630, 690, 780, 840, 900], labels=["09:30-10:30", "10:30-11:30", "11:30-13:00", "13:00-14:00", "14:00-15:00"], right=False)
data["price_bucket"] = pd.cut(data["pre_close"], [0, 5, 10, 20, 50, 100, np.inf], labels=["0-5", "5-10", "10-20", "20-50", "50-100", ">100"])
data["volume_bucket"] = pd.cut(data["dealVolume"], [0, 100, 200, 500, 1000, np.inf], labels=["1-100", "101-200", "201-500", "501-1000", ">1000"])
data["notional_bucket"] = pd.cut(data["planned_notional"], [0, 1000, 5000, 10000, 50000, np.inf], labels=["0-1k", "1k-5k", "5k-10k", "10k-50k", ">50k"])
data["side_label"] = data["side"].map({1: "Buy", -1: "Sell"})
data["low_vwap"] = data["vwap_bps"] < -50
data["low_twap"] = data["twap_bps"] < -50

# Exactly 20 candidate features. Categorical dummy columns are not counted separately.
# The models omit planned_notional and market_value to reduce redundant size measures.
definitions = [
    ("side", "Order", "At start", "1 for buy, -1 for sell"),
    ("trader_type", "Order", "At start", "Supplied TWAP/VWAP strategy label"),
    ("board", "Order", "At start", "Stock-code label from the unchanged mentor utils; historical naming retained"),
    ("pre_close", "Order", "At start", "Previous daily close; model uses its logarithm"),
    ("cfgVolume", "Order", "At start", "Planned shares; model uses their logarithm"),
    ("planned_notional", "Order", "At start", "Previous close x planned shares; order amount, NOT market capitalization"),
    ("start_minute", "Order", "At start", "Clock minutes after 09:30"),
    ("planned_minutes", "Order", "At start", "Planned duration excluding the 11:30-13:00 lunch break"),
    ("directional_return_bp", "Window", "After trading", "side x 10000 x (last close / first open - 1)"),
    ("minute_vol_bp", "Window", "After trading", "Population standard deviation of within-window minute log returns x 10000; not annualized"),
    ("mean_minute_range_bp", "Window", "After trading", "Mean of (high-low)/previous-minute close x 10000; a range proxy, not return volatility"),
    ("market_volume", "Window", "After trading", "Total market shares in the window; model uses log(1+x)"),
    ("market_value", "Window", "After trading", "Total market turnover in CNY"),
    ("zero_volume_share", "Window", "After trading", "Fraction of window bars with zero market volume"),
    ("limit_hit", "Window", "After trading", "At least one window bar touched an upper or lower price limit"),
    ("fill_ratio", "Execution", "After trading", "Executed shares / planned shares"),
    ("participation_rate", "Execution", "After trading", "Executed shares / market shares in the same window"),
    ("cancel_ratio", "Execution", "After trading", "Fully canceled count / sum of the three supplied order-status counts"),
    ("partial_cancel_ratio", "Execution", "After trading", "Partially canceled count / sum of the three supplied order-status counts"),
    ("executed_num", "Execution", "After trading", "Fully filled child-order count; model uses log(1+x)"),
]
pd.DataFrame(definitions, columns=["feature", "category", "availability", "definition"]).to_csv(output / "feature_dictionary.csv", index=False)
data.to_csv(output / "features.csv", index=False, float_format="%.10g")
print(f"Built 20 candidate features for {len(data):,} valid orders.")
