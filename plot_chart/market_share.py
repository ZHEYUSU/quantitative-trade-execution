from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

# Read data next to this script and save figures in output.
folder = Path(__file__).resolve().parent
data_folder = folder.parent / "data"
output = folder / "output"
output.mkdir(exist_ok=True)

# Identify the Shanghai and Shenzhen markets.
df = pd.read_csv(data_folder / "minute_kline_20250807.csv.gz")
df["market"] = df["code"].str.split(".").str[-1].map({"XSHG": "Shanghai", "XSHE": "Shenzhen"})
date = df["time"].iloc[0][:10]

# Each stock contributes one daily turnover value to the box plot.
daily = df.groupby(["market", "code"])["money"].sum()
totals = daily.groupby("market").sum()

fig, axes = plt.subplots(1, 2, figsize=(11, 5))
axes[0].pie(totals, labels=totals.index, autopct="%1.1f%%", startangle=90)
axes[0].set_title("Share of daily market turnover")

# A log scale makes the wide range of stock turnover easier to see.
# Zero-turnover stocks cannot be displayed on a log scale.
positive = daily[daily > 0]
axes[1].boxplot(
    [positive.loc["Shanghai"] / 1e6, positive.loc["Shenzhen"] / 1e6],
    tick_labels=["Shanghai", "Shenzhen"],
)
axes[1].set_yscale("log")
axes[1].set_title("Daily turnover per stock (positive values)")
axes[1].set_ylabel("Turnover (CNY million, log scale)")
axes[1].grid(axis="y", alpha=0.3)
fig.suptitle(date)
plt.tight_layout()
plt.savefig(output / "market_share.png", dpi=150)
plt.show()
