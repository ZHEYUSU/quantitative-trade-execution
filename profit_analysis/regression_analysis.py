"""Step 4: compare order-only and post-trade OLS/Ridge models on held-out stocks."""

from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import statsmodels.api as sm
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupShuffleSplit, GroupKFold, GridSearchCV
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import StandardScaler, OneHotEncoder

folder = Path(__file__).resolve().parent
output = folder / "output"
data = pd.read_csv(output / "features.csv")
target = data["vwap_bps"]

# Hold out entire stocks. Same-day task/market conditions may still be shared.
# This evaluates same-day cross-stock generalization, not future-day forecasting.
splitter = GroupShuffleSplit(n_splits=1, test_size=.2, random_state=42)
train, test = next(splitter.split(data, target, groups=data["symbol"]))
train_data, test_data = data.iloc[train], data.iloc[test]
y_train, y_test = target.iloc[train], target.iloc[test]
assert set(train_data["symbol"]).isdisjoint(test_data["symbol"])
split = data[["order_id", "symbol", "task_id"]].copy()
split["split"] = "train"
split.loc[test, "split"] = "test"
split.to_csv(output / "model_split.csv", index=False)

order_features = ["log_price", "log_size", "start_minute", "planned_minutes"]
diagnostic_features = ["directional_return_bp", "minute_vol_bp", "mean_minute_range_bp", "log_market_volume", "zero_volume_share", "limit_hit", "fill_ratio", "participation_rate", "cancel_ratio", "partial_cancel_ratio", "log_filled_orders"]
categorical = ["side_label", "trader_type", "board"]
feature_sets = {"order_only": order_features, "post_trade": order_features + diagnostic_features}
scores, cv_tables, coefficient_tables = [], [], []
predictions = test_data[["order_id", "symbol", "vwap_bps", "twap_bps", "dealValue"]].copy()


def score(name, estimate, truth=y_test):
    """Report test error in bp; a negative R2 is retained, not hidden."""
    residual = estimate - truth
    return {"model": name, "target": truth.name, "test_orders": len(truth), "mae_bp": mean_absolute_error(truth, estimate),
            "rmse_bp": np.sqrt(mean_squared_error(truth, estimate)), "r2": r2_score(truth, estimate),
            "value_weighted_mae_bp": np.average(np.abs(residual), weights=test_data["dealValue"])}


baseline = DummyRegressor(strategy="mean").fit(train_data[["log_size"]], y_train)
baseline_prediction = baseline.predict(test_data[["log_size"]])
scores.append(score("training_mean", baseline_prediction))
predictions["training_mean"] = baseline_prediction
twap_baseline = np.full(len(test_data), train_data["twap_bps"].mean())
scores.append(score("training_mean_twap_target", twap_baseline, test_data["twap_bps"]))
predictions["training_mean_twap_target"] = twap_baseline

# Preprocessing is fitted inside each CV training fold, never on the test stocks.
# Only these small loops over model families/features are used; no per-order loops.
for label, numeric in feature_sets.items():
    numeric = [name for name in numeric if train_data[name].nunique() > 1]
    preprocessing = ColumnTransformer([
        ("numeric", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), numeric),
        ("category", OneHotEncoder(drop="first", handle_unknown="ignore", sparse_output=False), categorical),
    ], verbose_feature_names_out=False)
    ols = Pipeline([("prepare", preprocessing), ("model", LinearRegression())])
    ols.fit(train_data, y_train)
    estimate = ols.predict(test_data)
    scores.append(score(f"{label}_ols", estimate))
    predictions[f"{label}_ols"] = estimate

    # Cluster-robust uncertainty allows dependence among orders in the same stock.
    design = ols.named_steps["prepare"].transform(train_data)
    names = ["intercept"] + list(ols.named_steps["prepare"].get_feature_names_out())
    fitted = sm.OLS(y_train.to_numpy(), sm.add_constant(design, has_constant="add")).fit(
        cov_type="cluster", cov_kwds={"groups": train_data["symbol"].to_numpy()})
    interval = fitted.conf_int()
    coefficients = pd.DataFrame({"feature": names, "coefficient_bp": fitted.params,
        "cluster_se": fitted.bse, "ci_low": interval[:, 0], "ci_high": interval[:, 1], "p_value": fitted.pvalues})
    coefficients.insert(0, "feature_set", label)
    coefficient_tables.append(coefficients)

    ridge = Pipeline([("prepare", preprocessing), ("model", Ridge())])
    search = GridSearchCV(ridge, {"model__alpha": [.1, 1, 10, 100, 1000, 10000, 100000, 1000000]},
        cv=GroupKFold(n_splits=3), scoring="neg_mean_absolute_error", n_jobs=1)
    search.fit(train_data, y_train, groups=train_data["symbol"])
    estimate = search.predict(test_data)
    result = score(f"{label}_ridge", estimate)
    result["alpha"] = search.best_params_["model__alpha"]
    scores.append(result)
    predictions[f"{label}_ridge"] = estimate
    cv = pd.DataFrame(search.cv_results_)[["param_model__alpha", "mean_test_score", "std_test_score"]]
    cv.insert(0, "feature_set", label)
    cv["mean_validation_mae_bp"] = -cv.pop("mean_test_score")
    cv_tables.append(cv)

    # Change the benchmark as a pre-specified robustness check, using the same split.
    # The Ridge penalty remains the value selected on VWAP training folds.
    twap_model = search.best_estimator_
    twap_model.fit(train_data, train_data["twap_bps"])
    twap_estimate = twap_model.predict(test_data)
    secondary = score(f"{label}_ridge_twap_target", twap_estimate, test_data["twap_bps"])
    secondary["alpha"] = search.best_params_["model__alpha"]
    scores.append(secondary)
    predictions[f"{label}_ridge_twap_target"] = twap_estimate

scores = pd.DataFrame(scores)
coefficients = pd.concat(coefficient_tables, ignore_index=True)
scores.to_csv(output / "model_scores.csv", index=False)
coefficients.to_csv(output / "ols_coefficients.csv", index=False)
pd.concat(cv_tables, ignore_index=True).to_csv(output / "ridge_validation.csv", index=False)
predictions.to_csv(output / "test_predictions.csv", index=False, float_format="%.10g")
configuration = {"seed": 42, "split_group": "symbol", "train_orders": len(train), "test_orders": len(test),
    "train_stocks": train_data["symbol"].nunique(), "test_stocks": test_data["symbol"].nunique(),
    "inner_cv": "3-fold GroupKFold by symbol", "numeric_features": feature_sets, "categorical_features": categorical,
    "alpha_grid": [.1, 1, 10, 100, 1000, 10000, 100000, 1000000],
    "target": "vwap_bps", "secondary_target": "twap_bps", "inference": "OLS standard errors clustered by symbol; common task/date dependence may remain"}
(output / "model_configuration.json").write_text(json.dumps(configuration, indent=2))

main = scores[~scores["model"].str.endswith("twap_target")]
fig, ax = plt.subplots(figsize=(10, 5))
ax.barh(main["model"], main["mae_bp"])
ax.set(xlabel="Held-out-stock MAE (bp; lower is better)", title="Out-of-sample execution-performance diagnostics")
fig.tight_layout()
fig.savefig(output / "model_comparison.png", dpi=150)
plt.close(fig)

# Numeric slopes are per training-sample standard deviation; categories are contrasts.
top = coefficients.query("feature_set == 'post_trade' and feature != 'intercept'").copy()
top = top.loc[top["coefficient_bp"].abs().nlargest(12).index].sort_values("coefficient_bp")
fig, ax = plt.subplots(figsize=(10, 6))
ax.errorbar(top["coefficient_bp"], top["feature"], xerr=[top["coefficient_bp"] - top["ci_low"], top["ci_high"] - top["coefficient_bp"]], fmt="o", capsize=3)
ax.axvline(0, color="black", linewidth=.8)
ax.set(xlabel="OLS coefficient (bp) with stock-clustered 95% interval", title="Conditional associations with VWAP performance")
fig.tight_layout()
fig.savefig(output / "ols_coefficients.png", dpi=150)
plt.close(fig)
print(scores[["model", "mae_bp", "rmse_bp", "r2"]].to_string(index=False))
