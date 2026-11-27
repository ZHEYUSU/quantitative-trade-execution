
# Algorithmic Trading Data Analysis Exercise

## Profit Calculation for Algorithmic Trading

1. Calculate benchmark prices (TWAP/VWAP) for each parent order.
2. Calculate parent-order-level profits (TWAP/VWAP).
3. Explain the meaning of the profit formula.

### Calculation Process

1. Calculate the benchmark price for each parent order.
2. Substitute the benchmark price into the profit formula to calculate the profit for each parent order.
3. Aggregate parent-order profits to calculate overall execution performance (in basis points).

### Results

(Summed across all parent orders)

| Benchmark | Total Profit |
| :--- | ---: |
| TWAP | 6,223.28 |
| VWAP | 3,740.40 |

### Benchmark Price

**TWAP (Time-Weighted Average Price)**

TWAP = (1 / N) × Σ P<sub>t</sub>

**VWAP (Volume-Weighted Average Price)**

VWAP = Σ A<sub>t</sub> / Σ V<sub>t</sub>

where:

- **N**: Number of minute bars
- **P<sub>t</sub>**: Minute-bar closing price
- **A<sub>t</sub>**: Market turnover
- **V<sub>t</sub>**: Market trading volume

### Execution Performance

**Profit**

Profit = d × (P<sub>b</sub> × Q<sub>e</sub> − A<sub>e</sub>)

**Performance (in basis points)**

Performance = 10,000 × Profit / A<sub>e</sub>

where:

- **d**: Trade direction (+1 for buy, −1 for sell)
- **P<sub>b</sub>**: Benchmark price (TWAP or VWAP)
- **Q<sub>e</sub>**: Executed volume
- **A<sub>e</sub>**: Executed value

Positive profit indicates better execution than the benchmark, while negative profit indicates worse execution.

## Data Table Descriptions

### `quote` (Parent Orders)

| Variable | Description |
| :--- | :--- |
| `symbol` | Stock code |
| `side` | Planned trade direction (1: Buy, -1: Sell) |
| `cfgVolume` | Configured volume |
| `dealVolume` | Executed volume |
| `dealValue` | Executed value |
| `calcStartTime` | Planned trade start time |
| `calcEndTime` | Planned trade end time |

### `minute_kline` (Minute-Level Market Data)

| Variable | Description |
| :--- | :--- |
| `time` | Minute-bar ending timestamp |
| `code` | Stock code |
| `open` | Opening price |
| `close` | Closing price |
| `high` | Highest price |
| `low` | Lowest price |
| `volume` | Trading volume |
| `money` | Market turnover |
| `avg` | Average traded price |
| `pre_close` | Previous minute's closing price |
| `high_limit` | Upper price limit |
| `low_limit` | Lower price limit |

**Note:** The timestamp `2025-07-03 09:31:00` represents the minute bar covering 09:30:00 to 09:31:00.
