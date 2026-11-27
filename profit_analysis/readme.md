
# Algorithmic Trading Data Analysis Exercise

## Parent-Order Performance Analysis

### Analysis Objectives

1. Calculate parent-order profits, examine the distribution of parent-order performance (in basis points), identify factors associated with execution performance, and investigate the characteristics of parent orders with performance below −50 bps.

2. Conduct bucket analysis by grouping parent orders across different dimensions, including time period, price range, market capitalization, and executed share volume. Compare execution performance and other metrics across these groups. Two examples of bucket labeling are provided in `utils.py`.

3. Construct additional metrics from the existing dataset to support performance attribution.

## Data Table Descriptions

### `quote` (Parent Orders)

| Variable | Description |
| :--- | :--- |
| `task_id` | Task ID (anonymized to protect client information) |
| `trader_type` | Execution strategy type (TWAP/VWAP) |
| `symbol` | Stock code |
| `side` | Planned trade direction (+1: Buy, −1: Sell) |
| `calcStartTime` | Planned trade start time |
| `calcEndTime` | Planned trade end time |
| `cfgVolume` | Configured volume |
| `dealVolume` | Executed volume |
| `dealValue` | Executed value |
| `pre_close` | Previous day's closing price |
| `executed_num` | Number of fully filled orders |
| `canceled_num` | Number of fully canceled orders |
| `partiallyCanceled_num` | Number of partially canceled orders |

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

## Additional Metrics for Performance Attribution

Additional metrics can be constructed from the existing market data.

### Market Volatility (Price Range Proxy)

Volatility = (High − Low) / Previous Close

### Price Change Rate During the Trading Period

Price Change Rate = (Close − Open) / Previous Close

### Price Limit Indicator

Limit Hit = (High = Upper Price Limit) OR (Low = Lower Price Limit)

This indicator identifies whether the stock reached either its upper or lower price limit during the trading period.
