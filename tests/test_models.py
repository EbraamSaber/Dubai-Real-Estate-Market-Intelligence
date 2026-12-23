import numpy as np
import pandas as pd
import pytest

import forecasting
import score


def kpi_rows():
    return pd.DataFrame({
        "area_key": list("ABCD"), "home_type": "Apartment", "price_growth_pct": [10, 5, 1, np.nan],
        "gross_yield_pct": [7, 6, 5, 9], "rent_growth_pct": [3, 2, 1, 9], "sales": [500, 300, 100, 900],
        "volatility_pct": [2, 5, 9, 1]})


def test_missing_parts_are_not_scored():
    assert list(score.eligible(kpi_rows()).area_key) == ["A", "B", "C"]


def test_best_on_every_part_scores_100_and_low_volatility_is_good():
    parts = score.normalise(score.eligible(kpi_rows()))
    assert list(score.score(parts).round(6)) == [100, 50, 0]
    assert parts.stability.iloc[0] == 100


def test_baseline_weights_match_the_approved_values():
    assert score.WEIGHTS == {"price_growth": 0.30, "yield": 0.25, "rent_growth": 0.20,
                             "activity": 0.15, "stability": 0.10}
    assert sum(score.WEIGHTS.values()) == pytest.approx(1)


@pytest.mark.parametrize("horizon", forecasting.HORIZONS)
def test_model_selection_never_sees_the_test_period(horizon):
    dates = forecasting.origins(pd.Timestamp("2026-11-01"), horizon)
    last_validation_target = dates["validation"][-1] + pd.DateOffset(months=horizon)
    assert last_validation_target <= dates["test"][0]
    assert dates["test"][-1] + pd.DateOffset(months=horizon) == pd.Timestamp("2026-11-01")


def test_features_do_not_look_ahead():
    index = pd.date_range("2020-01-01", periods=40, freq="MS")
    frame = pd.DataFrame({"v": np.linspace(100, 200, 40), "n": 50}, index=index)
    altered = frame.copy()
    altered.iloc[30:, 0] *= 3
    pd.testing.assert_frame_equal(forecasting.features(frame).iloc[:30], forecasting.features(altered).iloc[:30])


def test_a_forecast_needs_to_beat_no_change_with_small_error():
    def table(model_mae, mape):
        rows = [("m", "s", 6, split, model, mae, mae, mape, 0, 13)
                for split in ("validation", "test") for model, mae in (("naive", 10), ("drift", model_mae))]
        return pd.DataFrame(rows, columns=["metric", "series", "horizon", "split", "model", "mae", "rmse",
                                           "mape", "bias_pct", "points"])
    assert bool(forecasting.select(table(8, 5)).reliable[0])
    assert not forecasting.select(table(9.8, 5)).reliable[0]
    assert not forecasting.select(table(8, 15)).reliable[0]
