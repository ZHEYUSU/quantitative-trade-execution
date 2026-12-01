# Trade Execution Analytics

## Overview

This repository is a demonstration of the quantitative analysis I conducted during my internship, focusing on trade execution performance and transaction cost analysis (TCA). In light of the confidentiality agreement signed during my internship, the demo uses historical data that are no longer in operational use.

## Project Scope

The `readme.md` files within the individual directories contain the original task specifications provided by my internship mentor.

- **Profit Calculation:** Calculates order-level execution returns relative to TWAP and VWAP benchmarks.
- **Market Visualization:** Explores market activity and trading patterns through statistical visualizations.
- **Profit Analysis:** Examines execution performance and factors associated with execution returns.

The first two modules follow their respective task specifications. For `profit_analysis/`, after completing the required tasks, I independently extended the analysis through additional feature engineering, quantitative analysis, regression modeling, and model validation.

## Repository Structure

```text
trade-execution-analytics/
│
├── README.md
│
├── data/
│   ├── minute_kline_20250703.csv.gz  # Minute-level market data for July 3, 2025
│   ├── minute_kline_20250807.csv.gz  # Minute-level market data for August 7, 2025
│   ├── quote_calc_profit.csv.gz     # Order data for profit calculation
│   └── quote_profit_analysis.csv.gz # Order data for execution performance analysis
│
├── calc_profit/
│   ├── readme.md                    # Original task specifications
│   ├── calculate_profit.py          # Benchmark and execution return calculations
│   └── utils.py                     # Utility functions
│
├── plot_chart/
│   ├── readme.md                    # Original task specifications
│   ├── candlestick.py               # Candlestick charts
│   ├── distributions.py             # Market data distributions
│   ├── market_share.py              # Market share analysis
│   ├── market_turnover.py           # Market turnover analysis
│   └── output/                      # Generated visualizations
│
└── profit_analysis/
    ├── readme.md                    # Original task specifications
    ├── requirements.txt            # Python dependencies
    ├── prepare_orders.py           # Order preprocessing and market data alignment
    ├── build_features.py           # Trading-window feature engineering
    ├── analyze_performance.py      # Execution performance diagnostics
    ├── regression_analysis.py      # Regression modeling and validation
    ├── write_report.py             # Automated report generation
    ├── run_analysis.py             # Main analysis pipeline
    ├── utils.py                    # Utility functions
    └── reports/                     # Results, figures, and analytical report
```

All datasets are stored in the shared `data/` directory and compressed using gzip to reduce repository size and avoid redundant storage. The compressed CSV files can be read directly using `pandas` without manual decompression.

## Tools and Methods

- Python, pandas, NumPy
- Transaction Cost Analysis (TCA)
- TWAP and VWAP Benchmarking
- Exploratory Data Analysis and Visualization
- Feature Engineering
- OLS and Regularized Regression
- Out-of-Sample Validation
