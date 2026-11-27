# Algorithmic Trading Data Analysis Exercise


## Parent-Order Performance Analysis

### Calculate Parent-Order Data

1. Calculate parent-order profit, analyze the distribution of parent-order performance(bp), analyze which factors are related to profit, what characteristics do parent orders with performance below -50bp have?

2. Bucket analysis: Group parent orders by time period, price range, market capitalization range, executed share volume range and other dimensions, examine performance and other metrics across different dimensions, and see what you find; (There are many ways to assign labels, and 2 examples are provided in utils.py)

3. Consider how to create additional metrics from the existing dataset for performance attribution.

## Data Table Descriptions

### quote(Parent orders)

task_id: Task ID(anonymized because it contains client information)

trader_type: Strategy type(TWAP/Vwap)

symbol: Stock code

side: Planned trade direction (1:Buy, -1:Sell)

calcStartTime: Start time

calcEndTime: End time

cfgVolume: Configured volume

dealVolume: Executed volume

dealValue: Executed value

pre_close: Previous day closing price

executed_num: Number of fully filled orders

canceled_num: Number of fully canceled orders

partiallyCanceled_num: Number of partially canceled orders

### minute_kline(Minute-level market data)

time: Minute, note that 2025-07-03 09:31:00 represents the minute bar for 09:30:00 ~ 09:31:00

code: Stock code

open: Opening price

close: Closing price

high: Highest price

low: Lowest price

volume: Trading volume

money: Turnover

avg: Average traded price

pre_close: Previous minute closing price

high_limit: Upper price limit

low_limit: Lower price limit


    Additional metrics can be created:
    
        - Market volatility((high-low)/pre_close)
        
        - Price change rate during the trading period((close-open)/pre_close)
        
        - Whether either price limit was hit during the trading period((high==high_limit)|(low==low_limit)) and so on
