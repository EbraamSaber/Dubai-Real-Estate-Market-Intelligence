"""Backtested forecasts of monthly apartment price per sq ft and annual rent, 6 and 12 months ahead.

Splits are chronological. For each horizon the last 13 forecast origins form the test set;
the 13 origins used for model selection end early enough that their targets are already known
when the first test forecast is made. A forecast is published only if the model chosen on
validation also beats the 'no change' baseline on the test period.
"""
from __future__ import annotations

import warnings
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from statsmodels.tsa.statespace.sarimax import SARIMAX
from xgboost import DMatrix, XGBRegressor

warnings.filterwarnings("ignore")  # convergence notices from hundreds of small time-series fits

ROOT = Path(__file__).resolve().parents[2]
DATABASE = ROOT / "data" / "processed" / "dubai.duckdb"
HORIZONS = (6, 12)
ORIGINS = 13
MIN_HISTORY = 96      # consecutive months needed for an area series
MIN_PER_MONTH = 20    # records needed in every one of those months
AREAS_PER_METRIC = 10
NEEDED_GAIN = 0.95    # model error must be at most 95% of the baseline error
MAX_MAPE = 10.0       # a typical miss above 10% is too wide to inform a decision
FEATURES = ["r1", "r2", "r3", "r6", "r12", "c3", "c6", "c12", "month", "log_n"]


def load_series(con: duckdb.DuckDBPyConnection) -> dict:
    """{(metric, series): DataFrame(value, n) indexed by month} for apartments."""
    queries = {
        "sale_psf": ("SELECT month, median_psf v, sales n FROM sales_market_month WHERE home_type='Apartment'",
                     "SELECT d.label, a.month, a.median_psf v, a.sales n FROM sales_area_month a "
                     "JOIN dim_area d USING (area_key) WHERE home_type='Apartment'"),
        "rent_annual": ("SELECT month, median_rent v, contracts n FROM rent_market_month WHERE home_type='Apartment'",
                        "SELECT d.label, a.month, a.median_rent v, a.contracts n FROM rent_area_month a "
                        "JOIN dim_area d USING (area_key) WHERE home_type='Apartment'"),
    }
    series = {}
    for metric, (market_sql, area_sql) in queries.items():
        market = con.execute(market_sql + " AND month >= DATE '2012-01-01' ORDER BY month").df()
        series[(metric, "Dubai apartments")] = market.set_index("month")
        areas = con.execute(area_sql).df().sort_values("month")
        end = market["month"].max()
        candidates = []
        for label, group in areas.groupby("label"):
            group = group.set_index("month")[["v", "n"]]
            full = group.reindex(pd.date_range(group.index.min(), end, freq="MS"))
            bad = full["v"].isna() | (full["n"] < MIN_PER_MONTH)
            run = full.loc[bad[bad].index.max() + pd.offsets.MonthBegin(1):] if bad.any() else full
            if len(run) >= MIN_HISTORY:
                candidates.append((run["n"].tail(24).sum(), label, run))
        for _, label, run in sorted(candidates, key=lambda c: -c[0])[:AREAS_PER_METRIC]:
            series[(metric, label)] = run
    for key, frame in series.items():
        frame.index = pd.DatetimeIndex(frame.index, freq="MS")
    return series


def features(frame: pd.DataFrame) -> pd.DataFrame:
    """Information available at the end of each month (no look-ahead)."""
    log = np.log(frame["v"])
    step = log.diff()
    out = pd.DataFrame(index=frame.index)
    for lag, name in ((0, "r1"), (1, "r2"), (2, "r3"), (5, "r6"), (11, "r12")):
        out[name] = step.shift(lag)
    for span in (3, 6, 12):
        out[f"c{span}"] = log.diff(span)
    out["month"] = frame.index.month
    out["log_n"] = np.log(frame["n"])
    return out


def tree_predictions(pool: dict, origin: pd.Timestamp, horizon: int) -> dict:
    """Random Forest and XGBoost trained on all series of one metric, using only targets <= origin."""
    train_x, train_y, now = [], [], {}
    for name, frame in pool.items():
        table = features(frame)
        table["y"] = np.log(frame["v"]).shift(-horizon) - np.log(frame["v"])
        known = table[table.index <= origin - pd.DateOffset(months=horizon)].dropna()
        train_x.append(known[FEATURES])
        train_y.append(known["y"])
        if origin in table.index and table.loc[origin, FEATURES].notna().all():
            now[name] = table.loc[[origin], FEATURES]
    x, y = pd.concat(train_x), pd.concat(train_y)
    models = {
        "random_forest": RandomForestRegressor(n_estimators=200, min_samples_leaf=5, max_features=0.7,
                                               random_state=7, n_jobs=-1),
        "xgboost": XGBRegressor(n_estimators=200, max_depth=3, learning_rate=0.03, subsample=0.8,
                                random_state=7, n_jobs=4),
    }
    result = {name: {} for name in now}
    rows = pd.concat(now.values()) if now else None
    for model_name, model in models.items():
        model.fit(x, y)
        if rows is not None:
            for name, change in zip(now, model.predict(rows)):
                result[name][model_name] = float(pool[name].loc[origin, "v"] * np.exp(change))
    return result


def classic_predictions(history: pd.Series) -> dict:
    """Baselines and statistical models. Returns {model: {horizon: value}}."""
    log = np.log(history)
    last = history.iloc[-1]
    drift = (log.iloc[-1] - log.iloc[-13]) / 12
    out = {
        "naive": {h: last for h in HORIZONS},
        "drift": {h: last * np.exp(drift * h) for h in HORIZONS},
        "seasonal_naive": {h: history.iloc[-13 + h] if h <= 12 else last for h in HORIZONS},
    }
    fits = {
        "ets_damped": lambda: ExponentialSmoothing(log, trend="add", damped_trend=True).fit(),
        "sarima": lambda: SARIMAX(log, order=(1, 1, 1), seasonal_order=(1, 0, 0, 12),
                                  enforce_stationarity=False).fit(disp=False, maxiter=60),
    }
    for name, fit in fits.items():
        forecast = np.exp(np.asarray(fit().forecast(max(HORIZONS))))
        out[name] = {h: float(forecast[h - 1]) for h in HORIZONS}
    return out


def origins(end: pd.Timestamp, horizon: int) -> dict:
    test_last = end - pd.DateOffset(months=horizon)
    test = pd.date_range(end=test_last, periods=ORIGINS, freq="MS")
    validation = pd.date_range(end=test[0] - pd.DateOffset(months=horizon), periods=ORIGINS, freq="MS")
    return {"validation": validation, "test": test}


def backtest(series: dict):
    records = []
    for metric in sorted({m for m, _ in series}):
        pool = {name: frame for (m, name), frame in series.items() if m == metric}
        end = max(frame.index.max() for frame in pool.values())
        classic_cache: dict = {}
        for horizon in HORIZONS:
            for split, dates in origins(end, horizon).items():
                for origin in dates:
                    trees = tree_predictions(pool, origin, horizon)
                    for name, frame in pool.items():
                        history = frame.loc[:origin, "v"]
                        target = origin + pd.DateOffset(months=horizon)
                        if len(history) < 36 or target not in frame.index:
                            continue
                        if (name, origin) not in classic_cache:
                            classic_cache[(name, origin)] = classic_predictions(history)
                        predictions = {m: v[horizon] for m, v in classic_cache[(name, origin)].items()}
                        predictions.update(trees.get(name, {}))
                        for model, value in predictions.items():
                            records.append((metric, name, horizon, split, origin, target, model,
                                            float(value), float(frame.loc[target, "v"])))
        print(f"backtest finished: {metric}")
    return pd.DataFrame(records, columns=["metric", "series", "horizon", "split", "origin",
                                          "target", "model", "predicted", "actual"])


def evaluate(errors: pd.DataFrame) -> pd.DataFrame:
    e = errors.assign(ae=(errors.predicted - errors.actual).abs(),
                      se=(errors.predicted - errors.actual) ** 2,
                      ape=(errors.predicted / errors.actual - 1).abs() * 100,
                      bias=(errors.predicted / errors.actual - 1) * 100)
    table = e.groupby(["metric", "series", "horizon", "split", "model"]).agg(
        mae=("ae", "mean"), mse=("se", "mean"), mape=("ape", "mean"), bias_pct=("bias", "mean"),
        points=("ae", "size")).reset_index()
    table["rmse"] = np.sqrt(table.pop("mse"))
    return table


def select(table: pd.DataFrame) -> pd.DataFrame:
    """Choose on validation, then judge on test (beats no-change, and typical error is small enough)."""
    rows = []
    for key, group in table.groupby(["metric", "series", "horizon"]):
        validation = group[group.split == "validation"].set_index("model")
        test = group[group.split == "test"].set_index("model")
        if validation.empty or test.empty:
            continue
        best = validation["mae"].idxmin()
        reliable = (best != "naive"
                    and test.loc[best, "mape"] <= MAX_MAPE
                    and test.loc[best, "mae"] <= NEEDED_GAIN * test.loc["naive", "mae"]
                    and validation.loc[best, "mae"] <= NEEDED_GAIN * validation.loc["naive", "mae"])
        rows.append((*key, best, test.loc[best, "mae"], test.loc[best, "rmse"], test.loc[best, "mape"],
                     test.loc[best, "bias_pct"], test.loc["naive", "mae"], bool(reliable)))
    return pd.DataFrame(rows, columns=["metric", "series", "horizon", "model", "test_mae", "test_rmse",
                                       "test_mape", "test_bias_pct", "naive_test_mae", "reliable"])


def forecast(series: dict, errors: pd.DataFrame, chosen: pd.DataFrame) -> pd.DataFrame:
    """Refit on all data for reliable cases; 80% range from past backtest errors."""
    rows = []
    for item in chosen[chosen.reliable].itertuples():
        pool = {name: frame for (m, name), frame in series.items() if m == item.metric}
        frame = pool[item.series]
        origin = frame.index.max()
        if item.model in ("random_forest", "xgboost"):
            value = tree_predictions(pool, origin, item.horizon)[item.series][item.model]
        else:
            value = classic_predictions(frame["v"])[item.model][item.horizon]
        past = errors[(errors.metric == item.metric) & (errors.series == item.series)
                      & (errors.horizon == item.horizon) & (errors.model == item.model)]
        low, high = np.quantile(np.log(past.actual / past.predicted), [0.1, 0.9])
        if not value * np.exp(low) <= value <= value * np.exp(high):
            # past errors were one-sided: the model is biased, so nothing is published
            chosen.loc[item.Index, "reliable"] = False
            continue
        rows.append((item.metric, item.series, item.horizon, origin + pd.DateOffset(months=item.horizon),
                     item.model, value, value * np.exp(low), value * np.exp(high), frame["v"].iloc[-1]))
    return pd.DataFrame(rows, columns=["metric", "series", "horizon", "target", "model", "forecast",
                                       "low_80", "high_80", "latest_actual"])


def importance(series: dict, metric: str = "sale_psf", horizon: int = 6) -> pd.DataFrame:
    """Mean absolute SHAP value per feature for the pooled XGBoost model (built-in TreeSHAP)."""
    x, y = [], []
    for (m, _), frame in series.items():
        if m != metric:
            continue
        table = features(frame)
        table["y"] = np.log(frame["v"]).shift(-horizon) - np.log(frame["v"])
        table = table.dropna()
        x.append(table[FEATURES])
        y.append(table["y"])
    x, y = pd.concat(x), pd.concat(y)
    model = XGBRegressor(n_estimators=200, max_depth=3, learning_rate=0.03, subsample=0.8,
                         random_state=7).fit(x, y)
    contributions = model.get_booster().predict(DMatrix(x), pred_contribs=True)[:, :-1]
    return pd.DataFrame({"feature": FEATURES, "mean_abs_shap": np.abs(contributions).mean(axis=0)}
                        ).sort_values("mean_abs_shap", ascending=False)


def run(database: Path = DATABASE, reuse_backtest: bool = False):
    with duckdb.connect(str(database)) as con:
        series = load_series(con)
        errors = con.execute("SELECT * FROM forecast_errors").df() if reuse_backtest else backtest(series)
        metrics = evaluate(errors)
        chosen = select(metrics)
        output = forecast(series, errors, chosen)  # may also withdraw biased models from chosen
        results = {"forecast_errors": errors, "forecast_metrics": metrics, "forecast_selection": chosen,
                   "forecast_output": output,
                   "forecast_importance": importance(series)}
        for name, frame in results.items():
            con.register("frame", frame)
            con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM frame")
            con.unregister("frame")
    return results


if __name__ == "__main__":
    out = run()
    print(out["forecast_selection"].round(2).to_string(index=False))
    print(out["forecast_output"].round(0).to_string(index=False))
