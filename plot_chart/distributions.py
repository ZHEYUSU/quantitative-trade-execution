from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

# Read data next to this script and save figures in output.
folder = Path(__file__).resolve().parent
data_folder = folder.parent / "data"
output = folder / "output"
output.mkdir(exist_ok=True)

df = pd.read_csv(data_folder / "minute_kline_20250807.csv.gz")
df = df[df["code"].str.endswith((".XSHG", ".XSHE"))]
date = df["time"].iloc[0][:10]

# Use one observation per stock: the final close and total daily turnover.
daily = df.sort_values("time").groupby("code").agg(
    close=("close", "last"),
    turnover=("money", "sum"),
)

fig, axes = plt.subplots(1, 2, figsize=(11, 5))
axes[0].hist(daily["close"], bins=50, edgecolor="white")
axes[0].set_title("Closing price distribution")
axes[0].set_xlabel("Closing price (CNY)")
axes[0].set_ylabel("Number of stocks")
axes[1].hist(daily["turnover"] / 1e6, bins=50, edgecolor="white")
axes[1].set_title("Daily turnover distribution")
axes[1].set_xlabel("Turnover (CNY million)")
axes[1].set_ylabel("Number of stocks")
fig.suptitle(date)
plt.tight_layout()
plt.savefig(output / "distributions.png", dpi=150)

# Log scales reveal the relationship across different stock sizes.
# Exclude nonpositive values because logarithms are undefined for them.
positive = daily[(daily["close"] > 0) & (daily["turnover"] > 0)]
fig, ax = plt.subplots(figsize=(8, 5))
ax.scatter(positive["close"], positive["turnover"] / 1e6, s=10, alpha=0.4)
ax.set_xscale("log")
ax.set_yscale("log")
ax.set_title(f"Closing price vs daily turnover | {date}")
ax.set_xlabel("Closing price (CNY, log scale)")
ax.set_ylabel("Turnover (CNY million, log scale)")
ax.grid(alpha=0.3)
plt.tight_layout()
plt.savefig(output / "price_turnover.png", dpi=150)
plt.show()
