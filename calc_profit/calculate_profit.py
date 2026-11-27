from pathlib import Path
import pandas as pd
from utils import code_trans

# Read data and save results next to this script.
folder = Path(__file__).resolve().parent
data_folder = folder.parent / "data"

# Read data
quote = pd.read_csv(data_folder / "quote_calc_profit.csv.gz")
market = pd.read_csv(data_folder / "minute_kline_20250703.csv.gz")

# Match stock codes and times
market["code"] = code_trans(market["code"])
market["time"] = pd.to_datetime(market["time"])
quote["calcStartTime"] = pd.to_datetime("2025-07-03 " + quote["calcStartTime"])
quote["calcEndTime"] = pd.to_datetime("2025-07-03 " + quote["calcEndTime"])

# Match each parent order to its minute bars in (start, end]
quote["order_id"] = quote.index
matched = quote.merge(market, left_on="symbol", right_on="code")
matched = matched[
    (matched["time"] > matched["calcStartTime"])
    & (matched["time"] <= matched["calcEndTime"])
]

# Calculate benchmarks by parent order
benchmarks = matched.groupby("order_id").agg(
    twap=("close", "mean"),
    money=("money", "sum"),
    volume=("volume", "sum"),
)
benchmarks["vwap"] = benchmarks["money"] / benchmarks["volume"]
quote = quote.join(benchmarks[["twap", "vwap"]], on="order_id")

# Calculate profit and performance
quote["twap_profit"] = quote["side"] * (quote["twap"] * quote["dealVolume"] - quote["dealValue"])
quote["vwap_profit"] = quote["side"] * (quote["vwap"] * quote["dealVolume"] - quote["dealValue"])
quote["twap_bps"] = 10000 * quote["twap_profit"] / quote["dealValue"]
quote["vwap_bps"] = 10000 * quote["vwap_profit"] / quote["dealValue"]

# Save results and print totals
quote.to_csv(folder / "profit_results.csv", index=False)
print("TWAP profit:", round(quote["twap_profit"].sum(), 2))
print("VWAP profit:", round(quote["vwap_profit"].sum(), 2))
print("TWAP bps:", round(10000 * quote["twap_profit"].sum() / quote["dealValue"].sum(), 4))
print("VWAP bps:", round(10000 * quote["vwap_profit"].sum() / quote["dealValue"].sum(), 4))
