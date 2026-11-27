from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

# Read data next to this script and save figures in output.
folder = Path(__file__).resolve().parent
data_folder = folder.parent / "data"
output = folder / "output"
output.mkdir(exist_ok=True)

# The CSV contains one trading day. Use money for actual traded value.
df = pd.read_csv(data_folder / "minute_kline_20250807.csv.gz")
df["time"] = pd.to_datetime(df["time"])
df["market"] = df["code"].str.split(".").str[-1].map({"XSHG": "Shanghai", "XSHE": "Shenzhen"})

# Sum all stocks in each market for every minute.
turnover = df.groupby(["time", "market"])["money"].sum().unstack()

# Missing lunch-break minutes stay NaN, so the lines break during lunch.
minutes = pd.date_range(turnover.index.min(), turnover.index.max(), freq="min")
turnover = turnover.reindex(minutes)

fig, ax = plt.subplots(figsize=(10, 5))
ax.plot(turnover.index, turnover / 1e9, label=turnover.columns)
ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
ax.set_title(f"Market turnover per minute | {df['time'].dt.date.iloc[0]}")
ax.set_xlabel("Time")
ax.set_ylabel("Turnover (CNY billion)")
ax.legend()
ax.grid(alpha=0.3)
plt.tight_layout()
plt.savefig(output / "market_turnover.png", dpi=150)
plt.show()
