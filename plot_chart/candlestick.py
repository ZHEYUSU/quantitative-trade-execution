from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

# Read data next to this script and save figures in output.
folder = Path(__file__).resolve().parent
data_folder = folder.parent / "data"
output = folder / "output"
output.mkdir(exist_ok=True)

df = pd.read_csv(data_folder / "minute_kline_20250807.csv.gz")
df["time"] = pd.to_datetime(df["time"])

# Change this code to plot another stock.
symbol = "000001.XSHE"
stock = df[df["code"] == symbol].sort_values("time").reset_index(drop=True)

# Integer positions remove the empty lunch break from the chart.
# Red means close >= open; green means close < open.
colors = (stock["close"] >= stock["open"]).map({True: "red", False: "green"})
bottom = stock[["open", "close"]].min(axis=1)
height = (stock["close"] - stock["open"]).abs()

fig, ax = plt.subplots(figsize=(12, 5))
# Thin lines show low to high; candle bodies show open to close.
ax.vlines(stock.index, stock["low"], stock["high"], colors=colors, linewidth=0.8)
ax.bar(stock.index, height, bottom=bottom, width=0.7, color=colors)

# Draw a horizontal mark when open and close are equal.
flat = stock[stock["open"] == stock["close"]]
ax.hlines(flat["close"], flat.index - 0.35, flat.index + 0.35, colors="red", linewidth=0.8)
ticks = stock.index[::30]
ax.set_xticks(ticks, stock.loc[ticks, "time"].dt.strftime("%H:%M"))
ax.set_title(f"{symbol} | {stock['time'].dt.date.iloc[0]} | 1-minute candles (red: up, green: down)")
ax.set_xlabel("Time (lunch break omitted)")
ax.set_ylabel("Price (CNY)")
ax.grid(alpha=0.3)
plt.tight_layout()
plt.savefig(output / "candlestick.png", dpi=150)
plt.show()
