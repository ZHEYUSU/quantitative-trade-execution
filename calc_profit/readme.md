Algorithmic Trading Data Analysis Exercise


## Profit Calculation for Algorithmic Trading
1.Calculate parent-order benchmark prices(twap/vwap)
2.Calculate parent-order parent-order-level profit(twap/vwap)
3.Explain the meaning of the profit formula

### Calculation Process
1.First calculate the benchmark price for each parent order，2.Then substitute it into the formula to calculate profit for each parent order，3.Aggregate parent-order profits to calculate performance(bps)

### Answers
(Summed across all parent orders)
twap_profit = 6223.28
vwap_profit = 3740.40


### Formulas
Benchmark price：
twap = avg minute-bar close
vwap = Σ Market turnover / Σ Market trading volume

Profit：
Profit = Trade direction * (Benchmark price * Executed volume - Executed value)
Performance(in bp) = 10000 * Profit / Executed value


## Data Table Descriptions

### quote(Parent orders)
symbol:Stock code
side:Planned trade direction 1:Buy，-1:Sell
cfgVolume:Configured volume
dealVolume:Executed volume
dealValue:Executed value
calcStartTime:Planned trade start time
calcEndTime:Planned trade end time

### minute_kline(Minute-level market data)
time:Minute，note that 2025-07-03 09:31:00 represents the minute bar for 09:30:00 ~ 09:31:00
code:Stock code
open:Opening price
close:Closing price
high:Highest price
low:Lowest price
volume:Trading volume
money:Turnover
avg:Average traded price
pre_close:Previous minute closing price
high_limit:Upper price limit
low_limit:Lower price limit


