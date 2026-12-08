"""Step 5: build a local English report from the saved analysis results."""

from pathlib import Path
import base64
import importlib.metadata
import json
import platform
import pandas as pd

folder = Path(__file__).resolve().parent
# Use local analysis outputs, or a renamed reports folder containing the results.
output = folder / "output"
if not output.is_dir():
    output = folder / "reports"
meta = json.loads((output / "run_metadata.json").read_text())
config = json.loads((output / "model_configuration.json").read_text())
benchmarks = pd.read_csv(output / "benchmark_summary.csv")
buckets = pd.read_csv(output / "bucket_summary.csv")
scores = pd.read_csv(output / "model_scores.csv")
coefficients = pd.read_csv(output / "ols_coefficients.csv")
features = pd.read_csv(output / "feature_dictionary.csv")
quality = pd.read_csv(output / "data_quality.csv")
vwap = benchmarks.set_index("benchmark").loc["vwap"]
twap = benchmarks.set_index("benchmark").loc["twap"]
models = scores.set_index("model")
base, order, post = models.loc["training_mean"], models.loc["order_only_ridge"], models.loc["post_trade_ridge"]
morning = buckets.query("dimension == 'session' and bucket == '09:30-10:30'").iloc[0]
afternoon = buckets.query("dimension == 'session' and bucket == '14:00-15:00'").iloc[0]
slopes = coefficients.query("feature_set == 'post_trade'").set_index("feature")
direction = slopes.loc["directional_return_bp"]
cancel = slopes.loc["cancel_ratio"]
mae_improvement = 100 * (1 - post["mae_bp"] / base["mae_bp"])
weighting = "The weighted and equal-order means have opposite signs." if vwap["weighted_bps"] * vwap["mean_bps"] < 0 else "The weighted and equal-order means have the same sign but different magnitudes."
# Preserve the environment recorded with the existing analysis results.
if not (output / "environment.json").exists():
    versions = {name: importlib.metadata.version(name) for name in ["numpy", "pandas", "matplotlib", "scipy", "scikit-learn", "statsmodels"]}
    versions["python"] = platform.python_version()
    (output / "environment.json").write_text(json.dumps(versions, indent=2))


def table(frame):
    return frame.to_html(index=False, border=0, float_format=lambda value: f"{value:,.3f}", na_rep="—", classes="results")


def image_source(filename):
    # Embed the original PNG bytes so the HTML works without external images.
    encoded = base64.b64encode((output / filename).read_bytes()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


benchmark_table = benchmarks[["benchmark", "profit_cny", "weighted_bps", "mean_bps", "median_bps", "below_minus50_rate"]].copy()
benchmark_table["below_minus50_rate"] *= 100
benchmark_table.columns = ["Benchmark", "Profit (CNY)", "Weighted bp", "Mean bp", "Median bp", "Below -50 bp (%)"]
group_table = buckets[buckets["dimension"].isin(["session", "trader_type", "side_label"])][["dimension", "bucket", "orders", "weighted_vwap_bps", "low_vwap_rate"]].copy()
group_table["low_vwap_rate"] *= 100
group_table.columns = ["Dimension", "Group", "Orders", "Weighted VWAP bp", "Below -50 bp (%)"]
score_table = scores[["model", "target", "mae_bp", "rmse_bp", "r2", "value_weighted_mae_bp", "alpha"]].copy()
score_table.columns = ["Model", "Target", "MAE (bp)", "RMSE (bp)", "R squared", "Value-weighted MAE (bp)", "Ridge alpha"]

html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Equity Execution Quality Analysis</title>
<style>
body {{font:16px/1.65 system-ui, sans-serif;color:#203047;background:#f3f5f8;margin:0}}
main {{max-width:1080px;margin:30px auto;padding:42px;background:white;border-radius:10px}}
h1,h2,h3 {{line-height:1.25;color:#122c4d}} h1 {{font-size:34px}} h2 {{margin-top:42px;border-top:1px solid #dce2eb;padding-top:24px}}
.subtitle {{color:#596a7f}} .lead {{font-size:18px;border-left:4px solid #2671ae;padding:12px 20px;background:#f2f7fc}}
.scroll {{overflow-x:auto}} table {{border-collapse:collapse;width:100%;font-size:13px;margin:18px 0}}
th,td {{padding:9px 10px;text-align:left;border-bottom:1px solid #dce2eb;vertical-align:top}} th {{background:#edf2f7}}
img {{display:block;width:100%;height:auto;margin:16px 0}} figcaption {{color:#596a7f;font-size:14px}} figure {{margin:24px 0}}
code,pre {{background:#eef2f6;border-radius:4px}} code {{padding:2px 4px}} pre {{padding:16px;overflow:auto}}
a {{color:#17639b}} .small {{font-size:14px;color:#596a7f}} @media print {{body{{background:white}}main{{margin:0;padding:0}}h2{{break-after:avoid}}figure{{break-inside:avoid}}}}
</style></head><body><main>
<h1>Equity Execution Quality Analysis</h1>
<p class="subtitle">Single-day parent-order transaction cost analysis | {meta['date']} | TWAP, VWAP and opening/closing benchmarks</p>
<p class="lead">Across {meta['valid_orders']:,} evaluable orders, value-weighted execution performance was
{vwap['weighted_bps']:+.2f} bp against window VWAP and {twap['weighted_bps']:+.2f} bp against window TWAP.
{vwap['below_minus50_rate']:.2%} of orders underperformed VWAP by more than 50 bp.
An order-only Ridge model achieved held-out-stock R squared of {order['r2']:.3f}; adding post-trade information raised it to {post['r2']:.3f}.
The richer model is an execution diagnostic, not an estimate available before trading.</p>

<h2>1. Research questions and data</h2>
<p>This study asks how well parent orders were executed relative to market-price benchmarks, which groups have elevated underperformance,
and how much cross-order variation can be explained by order characteristics, realized market conditions and execution outcomes.
The input contains {meta['market_rows']:,} minute bars for {meta['market_stocks']:,} stocks and {meta['order_rows']:,} parent-order records.
Evaluable orders cover {meta['valid_order_stocks']:,} stocks. All observations come from one trading day.</p>
<p>The {meta['unique_task_ids']:,} distinct task IDs are shared across stocks, so task ID alone is not an order key.
A separate row-based order ID preserves every original record. No raw rows are deleted or altered in the input files.
Records with missing direction, missing execution, nonpositive execution or unavailable benchmarks are kept in the audit outputs.
Exclusion categories below are assigned in priority order and are mutually exclusive; underlying quality flags can overlap.</p>
{table(quality)}
<p class="small">The raw data contain {meta['overlapping_quality_flags']['missing_direction']:,} missing/invalid directions,
{meta['overlapping_quality_flags']['missing_execution']:,} missing/nonfinite execution pairs and
{meta['overlapping_quality_flags']['zero_execution']:,} zero-execution records; these counts must not be added together.</p>

<h2 id="benchmarks">2. Benchmarks and financial interpretation</h2>
<p>Minute bars use end timestamps. A bar stamped 09:31 represents 09:30–09:31, so a parent order includes bars in
<code>(start, end]</code>. Stock-by-minute arrays and cumulative sums calculate all interval totals without expanding
every order against a full day of bars. Planned trading duration excludes the 11:30–13:00 lunch break.</p>
<p>Window TWAP is the arithmetic mean of minute closes. Window VWAP is market turnover divided by market share volume.
Window open/close use the first bar's open and last bar's close. Daily open/close use the first and last bars of the supplied day.
Daily open is a minute-data proxy; it is not independently verified against an official auction opening price.</p>
<pre>Execution price = executed value / executed shares
Profit = side × (benchmark price × executed shares − executed value)
Performance in bp = 10,000 × profit / executed value
side = +1 for buys and −1 for sells</pre>
<p>Positive performance means buying below or selling above the benchmark. These are benchmark-relative execution savings,
not portfolio investment returns. The denominator follows the supplied exercise throughout; other TCA conventions may normalize by benchmark notional.
Fees, spreads and a causal decomposition of own market impact are unavailable in these inputs.</p>
<div class="scroll">{table(benchmark_table)}</div>
<p>{weighting} For VWAP, the equal-order mean is {vwap['mean_bps']:+.2f} bp, while the value-weighted result is {vwap['weighted_bps']:+.2f} bp.
The former gives each order equal weight; the latter divides total benchmark-relative profit by total executed value.
Neither should substitute for the other. Opening/closing benchmarks answer different questions from window averages and include different exposure to market movements.</p>
<figure><img src="{image_source('benchmark_comparison.png')}" alt="Equal-order and value-weighted performance across six benchmarks"></figure>

<h2>3. Distribution, tails and group comparisons</h2>
<p>VWAP median performance is {vwap['median_bps']:+.2f} bp. The fifth percentile is {vwap['p05_bps']:+.2f} bp,
and the mean among orders at or below that percentile is {vwap['worst5_mean_bps']:+.2f} bp.
The histogram displays the central 99% for readability; all tables, correlations and model fits retain the full evaluable sample.</p>
<figure><img src="{image_source('performance_distribution.png')}" alt="TWAP and VWAP performance distributions with a minus 50 bp threshold"></figure>
<p>For orders starting in 09:30–10:30, the VWAP underperformance rate is {morning['low_vwap_rate']:.2%}, versus
{afternoon['low_vwap_rate']:.2%} for 14:00–15:00. These are within-group rates, not counts of bad orders.
Early and late orders differ in duration, size and market conditions, so the difference is descriptive rather than a causal time-of-day effect.</p>
<div class="scroll">{table(group_table)}</div>
<p>Strategy groups are highly unequal in both order count and order size. A strategy's unconditional mean therefore does not identify its causal advantage.
The bucket outputs also compare price, executed shares, estimated order amount and the supplied board labels.
Estimated order amount is previous close times planned shares; it is not stock market capitalization.</p>
<figure><img src="{image_source('bucket_underperformance.png')}" alt="Within-group VWAP underperformance rates"></figure>
<figure><img src="{image_source('intraday_performance.png')}" alt="Value-weighted TWAP and VWAP performance by planned start time"></figure>
<figure><img src="{image_source('benchmark_agreement.png')}" alt="Hexbin comparison of individual TWAP and VWAP performance"><figcaption>Identical orders can receive different evaluations under TWAP and VWAP. The diagonal indicates equal benchmark performance.</figcaption></figure>

<h2 id="features">4. Feature construction and econometric design</h2>
<p>The feature dictionary defines 20 candidates: eight order attributes, seven trading-window measures and five execution measures.
Planned notional and market turnover remain in descriptive analysis but are omitted from the regression feature set to reduce redundant size measures.
Log transformations are used for price, planned shares, market volume and filled child-order count.</p>
<p>Minute volatility is the population standard deviation of within-window log returns, in bp, without annualization.
The first return uses the first bar's open-to-close change; later returns use consecutive closes, including the lunch price change if the order spans lunch.
Mean minute high-low range is a separate range proxy. Cancellation ratios use only the three supplied order-status counts as their denominator.</p>
<div class="scroll">{table(features)}</div>
<p>OLS estimates conditional associations. Numeric slopes are per training-sample standard deviation; categorical slopes are contrasts against an omitted category.
Stock-clustered standard errors allow within-stock dependence, but do not fully account for dependence across stocks sharing tasks and the same market day.
Ridge shrinks coefficients to assess stability when predictors are related. A large coefficient or a small p-value is not a causal attribution.</p>
<p>The two feature sets are deliberately separate. The order-only specification uses information available at planned start.
The post-trade specification additionally uses realized trends, volatility, market activity, limit hits and execution outcomes.
Neither execution price nor benchmark profit is used as a predictor.</p>

<h2 id="validation">5. Held-out-stock validation and results</h2>
<p>A fixed seed of 42 assigns {config['train_stocks']:,} stocks ({config['train_orders']:,} orders) to training and
{config['test_stocks']:,} stocks ({config['test_orders']:,} orders) to the final test set, with no stock overlap.
Three-fold grouped cross-validation within training selects Ridge alpha by unweighted MAE from
<code>{config['alpha_grid']}</code>. Imputation, scaling and categorical encoding are fitted inside each training fold.
The initial grid was extended when its best training-CV value lay at the upper boundary; no test score is used for penalty selection.</p>
<p>A training-mean baseline anchors the comparison. The main outcome is VWAP bp. A secondary TWAP analysis uses the same split and the VWAP-selected Ridge penalty,
so it is a benchmark sensitivity check rather than a separately optimized TWAP model. Orders are equally weighted in fitting; value-weighted test MAE is also reported.</p>
<div class="scroll">{table(score_table)}</div>
<p>The post-trade Ridge model changes test MAE from {base['mae_bp']:.2f} to {post['mae_bp']:.2f} bp, a {mae_improvement:.2f}% reduction,
while RMSE changes from {base['rmse_bp']:.2f} to {post['rmse_bp']:.2f} bp.
Compare this with the order-only R squared of {order['r2']:.3f}: much of the explainable variation is associated with information observed during or after trading.
Value-weighted MAE is {post['value_weighted_mae_bp']:.2f} bp versus {base['value_weighted_mae_bp']:.2f} bp for the baseline.
Improving an equal-order error measure does not guarantee better diagnostics for the largest orders.</p>
<figure><img src="{image_source('model_comparison.png')}" alt="Held-out-stock mean absolute errors for the baseline and regression models"></figure>
<p>In the post-trade OLS fit, direction-adjusted window return has a coefficient of {direction['coefficient_bp']:+.2f} bp per standard deviation
(stock-clustered 95% interval {direction['ci_low']:+.2f} to {direction['ci_high']:+.2f}).
Its positive association with VWAP-relative performance does not imply that adverse market moves improve execution.
Window movement and the benchmark share the same realized price path; without fill timestamps, execution timing cannot be separated from benchmark mechanics.
The cancellation-ratio coefficient is {cancel['coefficient_bp']:+.2f} bp (interval {cancel['ci_low']:+.2f} to {cancel['ci_high']:+.2f}),
an association that may reflect both market difficulty and execution decisions.</p>
<figure><img src="{image_source('ols_coefficients.png')}" alt="OLS conditional coefficients and clustered confidence intervals"></figure>

<h2>6. Conclusions and limits</h2>
<p>The analysis demonstrates why benchmark choice, weighting and sample composition should be stated explicitly in execution-quality evaluation.
Tail and bucket statistics identify areas for further investigation; the regressions quantify associations and their cross-stock generalization on the same day.
The principal distinction is between explaining realized execution outcomes and predicting costs before an order starts.</p>
<ul>
<li>One trading day cannot establish stability across dates or market regimes. Held-out stocks still share this day's market and may share task IDs with training stocks.</li>
<li>Minute bars cannot recover the exact arrival quote, spread, within-minute execution timing or own-trade price impact.</li>
<li>Completed-order bp excludes unexecuted volume and its opportunity cost; it is not full implementation shortfall.</li>
<li>Order and strategy allocation is observational. Conditional regression coefficients do not establish causal strategy effects.</li>
<li>Market capitalization is absent. The unchanged mentor board-label mapping is retained as a supplied grouping convention, not a current exchange classification reference.</li>
<li>Tail observations remain in the analysis. Single-day extreme orders and correlated predictors can materially affect coefficients and error measures.</li>
</ul>
<p>The next research step would be additional trading days for chronological validation, followed by quote/fill timestamps for more precise benchmark and cost decomposition.</p>

<h2>7. Reproduction and downloadable results</h2>
<p>Keep <code>quote_profit_analysis.csv.gz</code> and <code>minute_kline_20250703.csv.gz</code> in the project root <code>data/</code> folder. Keep <code>utils.py</code> next to the scripts.
From the repository root, install dependencies and run the complete profit-analysis pipeline:</p>
<pre>python3 -m pip install -r profit_analysis/requirements.txt
python3 profit_analysis/run_analysis.py</pre>
<p>The runner executes <code>prepare_orders.py</code>, <code>build_features.py</code>, <code>analyze_performance.py</code>,
<code>regression_analysis.py</code> and <code>write_report.py</code> in order. It automatically generates the report; there is no need to run <code>write_report.py</code> again afterward.
This runner only runs the <code>profit_analysis</code> module. See the repository README for commands to run the separate profit-calculation and plotting modules.
All generated CSV tables, figures, metadata and the report are saved in <code>profit_analysis/output/</code>.</p>
<p>If the complete analysis results already exist and only the report needs updating, run the following command from the repository root:</p>
<pre>python3 profit_analysis/write_report.py</pre>
<p>This reads existing CSV tables, PNG figures and JSON metadata without rerunning the analysis. The published <code>profit_analysis/reports/</code> folder does not include the required CSV tables, so a fresh download must run the complete pipeline before regenerating the report.</p>
<p>The published <code>profit_analysis/reports/</code> folder contains the HTML report, seven PNG figures and three JSON metadata files for convenient reading and reference.
Reading the report requires no Python execution. All seven figures are embedded in the HTML, so it can be downloaded or moved on its own.</p>
<p>Complete CSV tables and order-level results can be regenerated by running the analysis pipeline. They are saved in <code>profit_analysis/output/</code>.</p>
<p>Input hashes are recorded in <a href="run_metadata.json">run_metadata.json</a>; feature sets and split settings are recorded in
<a href="model_configuration.json">model_configuration.json</a>. Package versions are recorded in <a href="environment.json">environment.json</a>.
These metadata links require the corresponding JSON files alongside the HTML.</p>
<p class="small">Method references:
<a href="https://scikit-learn.org/stable/modules/linear_model.html">scikit-learn linear models</a>;
<a href="https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.GroupKFold.html">grouped cross-validation</a>;
<a href="https://scikit-learn.org/stable/common_pitfalls.html">preprocessing and leakage</a>;
<a href="https://www.statsmodels.org/stable/generated/statsmodels.regression.linear_model.OLSResults.get_robustcov_results.html">statsmodels robust covariance</a>.</p>
</main></body></html>"""
(output / "report.html").write_text(html, encoding="utf-8")
print(f"Wrote {output / 'report.html'}")
