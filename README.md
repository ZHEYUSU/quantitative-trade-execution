# Trade Execution Analytics

Three Python modules calculate parent-order execution performance, plot market data, and analyze execution quality. Shared input data are stored as compressed CSV files in `data/` and read directly by pandas.

## Directory structure

```text
trade-execution-analytics/
├── README.md
├── data/
│   ├── minute_kline_20250703.csv.gz
│   ├── minute_kline_20250807.csv.gz
│   ├── quote_calc_profit.csv.gz
│   └── quote_profit_analysis.csv.gz
├── calc_profit/
│   ├── calculate_profit.py
│   ├── utils.py
│   ├── readme.md
│   └── profit_results.csv                 # generated result
├── plot_chart/
│   ├── market_turnover.py
│   ├── market_share.py
│   ├── distributions.py
│   ├── candlestick.py
│   ├── readme.md
│   └── output/                            # generated PNG figures
└── profit_analysis/
    ├── run_analysis.py
    ├── prepare_orders.py
    ├── build_features.py
    ├── analyze_performance.py
    ├── regression_analysis.py
    ├── write_report.py
    ├── requirements.txt
    ├── utils.py
    ├── readme.md
    ├── reports/                           # published report, PNGs and JSON metadata (GitHub)
    └── output/                            # complete results generated locally
```

## Input data

| Module | Minute market data | Parent-order data |
|---|---|---|
| `calc_profit` | `data/minute_kline_20250703.csv.gz` | `data/quote_calc_profit.csv.gz` |
| `plot_chart` | `data/minute_kline_20250807.csv.gz` | — |
| `profit_analysis` | `data/minute_kline_20250703.csv.gz` | `data/quote_profit_analysis.csv.gz` |

Each input-reading script locates the project root through its own file location:

```python
folder = Path(__file__).resolve().parent
data_folder = folder.parent / "data"
```

Inputs therefore resolve independently of the terminal's working directory. Keep the `data/` folder and the three module folders together when moving the project. The original exercise instructions remain in each module's `readme.md`.

## Run the project

Run the following commands in a terminal from the repository root (the folder containing this README). The three modules run independently. Install the recorded dependencies first:

```bash
python3 -m pip install -r profit_analysis/requirements.txt
```

Calculate the introductory profit results:

```bash
python3 calc_profit/calculate_profit.py
```

Generate the five market figures:

```bash
python3 plot_chart/market_turnover.py
python3 plot_chart/market_share.py
python3 plot_chart/distributions.py
python3 plot_chart/candlestick.py
```

Run the complete execution-quality analysis in order:

```bash
python3 profit_analysis/run_analysis.py
```

The analysis runner prepares order metrics, builds features, creates descriptive results, fits regression models, and automatically calls `write_report.py` to generate `profit_analysis/output/report.html`. You do not need to run `write_report.py` separately after the pipeline finishes. This runner only runs the `profit_analysis` module; it does not run the profit-calculation or plotting modules above.

To update only the report after the complete analysis results have already been generated, run:

```bash
python3 profit_analysis/write_report.py
```

This reads the existing CSV tables, PNG figures and JSON metadata without rerunning preprocessing, feature engineering or regression. A fresh download containing only the published `reports/` files does not contain the required CSV tables; run `run_analysis.py` first if you want to regenerate the report.

To read the published report, open `profit_analysis/reports/report.html` in a browser. No Python execution is required. All seven figures are embedded in the HTML, so the report can also be downloaded or moved on its own.

## Outputs

`profit_analysis/reports/` contains the published HTML report, seven PNG figures and three JSON metadata files on GitHub. The PNGs support separate viewing or downloading, and the JSON files record the analysis configuration and environment. Complete CSV results are not included in this published folder.

Running the code generates the following local outputs:

- `calc_profit/profit_results.csv`: introductory order-level benchmarks, profits and performance.
- `plot_chart/output/`: minute turnover, market shares, distributions, scatter plot and candlestick PNGs.
- `profit_analysis/output/`: order-level results, data-quality diagnostics, feature definitions, bucket summaries, model results, validation outputs, figures and the English report.

The execution-quality study uses one trading day. Its held-out-stock validation measures same-day cross-stock generalization; the report distinguishes order-only inputs from post-trade diagnostic features.
