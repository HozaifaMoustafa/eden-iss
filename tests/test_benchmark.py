import numpy as np
import pandas as pd
import pytest

from ceafaults import detectors, features
from ceafaults.config import CONTEXT, FAULTS, FREQ, LIMITS, PARTNER, RESOLUTION, SCORED, WINDOW
from ceafaults.evaluate import auc_against, scenario_metrics
from ceafaults.faults import inject, make_scenarios
from ceafaults.forecasts import STEP, forecast_all, forecast_features
from ceafaults.ingest import fill_unchanged, frozen_mask, mask_error_codes
from ceafaults.windows import Windows, cut, to_grid


@pytest.fixture
def windows():
    rng = np.random.default_rng(0)
    hour = np.tile((np.arange(WINDOW) * 5 / 60) % 24, (6, 1))
    temp = 20 + 5 * np.sin(2 * np.pi * hour / 24) + rng.normal(0, 0.1, hour.shape)
    rh = np.clip(70 - 15 * np.sin(2 * np.pi * hour / 24) + rng.normal(0, 0.5, hour.shape), 0, 100)
    return Windows({"temp": temp, "rh": rh}, hour, np.array(["a"] * 6), np.arange(6).astype("datetime64[ns]"))


@pytest.mark.parametrize("channel", ["temp", "rh"])
@pytest.mark.parametrize("fault", FAULTS)
def test_injection_touches_only_labeled_points(windows, channel, fault):
    clean = windows.values[channel][0]
    before = clean.copy()
    x, label = inject(clean, channel, fault, 1, np.random.default_rng(1))
    assert np.array_equal(clean, before), "the input must not be modified"
    assert np.array_equal(x[~label], clean[~label])
    assert label.any() and not label[:CONTEXT].any()
    assert x.min() >= LIMITS[channel][0] and x.max() <= LIMITS[channel][1]


def test_bias_flips_sign_when_saturated():
    clean = np.full(WINDOW, 98.0)
    for seed in range(10):
        x, label = inject(clean, "rh", "bias", 2, np.random.default_rng(seed))
        assert np.allclose(x[label], 78)


def test_stuck_is_skipped_on_a_flat_signal():
    assert inject(np.full(WINDOW, 20.0), "temp", "stuck", 0, np.random.default_rng(0)) is None


def test_scenarios_are_reproducible(windows):
    a, b = (make_scenarios(windows, "temp", 7) for _ in range(2))
    assert np.array_equal(a["x"], b["x"]) and len(a["x"]) == 6 * 6 * 3


def test_features_are_causal(windows):
    """Changing the future must not change any score or feature in the past."""
    x, p = windows.values["temp"], windows.values["rh"]
    cut_at = CONTEXT + 200
    x2, p2 = x.copy(), p.copy()
    x2[:, cut_at:] += 9
    p2[:, cut_at:] -= 9
    for function, a, b in (
        (features.own_features, x, x2),
        (features.partner_features, p, p2),
        (features.partner_levels, p, p2),
    ):
        one, two = features.stack(function(a)), features.stack(function(b))
        assert np.allclose(one[:, :200], two[:, :200], atol=1e-3)
    for cls in detectors.DETECTORS[:3]:
        one, two = cls().score(x, p, windows.hour), cls().score(x2, p2, windows.hour)
        assert np.allclose(one[:, :200], two[:, :200], atol=1e-6)


def test_lstm_scores_are_causal(windows):
    pytest.importorskip("torch")
    model = detectors.LstmAutoencoder().fit(windows, "temp", 0, epochs=1)
    x = windows.values["temp"]
    x2 = x.copy()
    x2[:, CONTEXT + 200 :] += 9
    one, two = model.score(x, None, None), model.score(x2, None, None)
    assert one.shape == (6, SCORED)
    assert np.allclose(one[:, :200], two[:, :200], atol=1e-5)
    assert not np.allclose(one[:, 210:], two[:, 210:])


@pytest.mark.parametrize("cls", [d for d in detectors.DETECTORS if d is not detectors.LstmAutoencoder])
def test_detectors_find_a_large_spike(windows, cls):
    x = windows.values["temp"].copy()
    x[:, CONTEXT + 100] += 12
    score = cls().fit(windows, "temp", 0).score(x, windows.values[PARTNER["temp"]], windows.hour)
    assert score.shape == (6, SCORED)
    assert (score[:, 100] >= np.quantile(score, 0.95)).all()


def test_run_length():
    assert features.run_length(np.array([[1, 1, 1, 2, 2, 1]])).tolist() == [[1, 2, 3, 1, 2, 1]]


def test_fill_unchanged_needs_a_live_logger_and_a_matching_value():
    index = pd.date_range("2024", periods=5, freq=FREQ)
    values = pd.Series([100, np.nan, np.nan, np.nan, 100.0], index)
    alive = pd.Series(True, index)
    assert fill_unchanged(values, alive, 2)[0].eq(100).all()
    assert fill_unchanged(values, ~alive, 2)[0].isna().sum() == 3
    values.iloc[-1] = 80
    assert fill_unchanged(values, alive, 2)[0].isna().sum() == 3


def test_error_codes_and_freezes():
    frame = pd.DataFrame({"temp": [-9.99, -5, 20, 55], "rh": [0, 50, 100, 101.0]})
    masked, counts = mask_error_codes(frame)
    assert counts == {"temp": 3, "rh": 2}
    assert masked["rh"].tolist()[1:3] == [50, 100]
    frame = pd.DataFrame({"a": [1.0, 2] + [5.0] * 14 + [6], "b": [3.0, 1] + [7.0] * 14 + [8]})
    assert frozen_mask(frame).sum() == 13


def test_split_has_no_overlap_in_time():
    index = pd.date_range("2024-01-01", periods=WINDOW * 40, freq=FREQ)
    parts = [
        pd.DataFrame({"facility": "f", "unit": u, "time": index[s:], "temp": 20.0, "rh": 50.0})
        for u, s in (("a", 0), ("b", 333))
    ]
    out = cut(pd.concat(parts))
    length = np.timedelta64(5 * WINDOW, "m")
    last_train = max(out["fit"].start.max(), out["calibration"].start.max()) + length
    assert last_train <= out["test"].start.min()


def test_metrics():
    assert auc_against(np.array([0.0, 1, 2, 3]), np.array([4.0])) == 1
    assert auc_against(np.zeros(4), np.zeros(3)) == 0.5
    result = scenario_metrics(np.array([1, 1, 0, 0], bool), np.array([1, 0, 1, 0], bool))
    assert result["f1"] == result["precision"] == result["recall"] == 0.5


@pytest.mark.parametrize("channel", ["temp", "rh"])
@pytest.mark.parametrize("fault", FAULTS)
def test_injected_values_stay_on_the_sensor_grid(windows, channel, fault):
    """Otherwise a model can recognize the injection by its decimals instead of the fault."""
    clean = to_grid(windows.values[channel][0], channel)
    x, label = inject(clean, channel, fault, 1, np.random.default_rng(3))
    steps = x[label] / RESOLUTION[channel]
    assert np.allclose(steps, np.round(steps), atol=1e-6)


def test_slow_drift_keeps_repeated_readings():
    clean = np.full(WINDOW, 20.0)
    x, label = inject(clean, "temp", "drift", 0, np.random.default_rng(0))
    assert (np.diff(x[label]) == 0).mean() > 0.9


def test_equal_weights_change_nothing_and_unequal_weights_do(windows):
    fit = detectors.Supervised().fit
    x, partner = windows.values["temp"], windows.values["rh"]
    plain, equal, skewed = (
        fit(windows, "temp", 0, 1, w).score(x, partner, windows.hour)
        for w in (None, np.ones(6), np.array([1, 1, 1, 1, 1, 30.0]))
    )
    assert np.array_equal(plain, equal)
    assert not np.array_equal(plain, skewed)


def test_uncapped_cut_keeps_the_same_split():
    time = pd.date_range("2024-01-01", periods=WINDOW * 100, freq=FREQ)
    rng = np.random.default_rng(0)
    tidy = pd.DataFrame(
        {"time": time, "unit": "a", "temp": rng.normal(20, 1, len(time)), "rh": rng.normal(60, 1, len(time))}
    )
    capped, full = cut(tidy, max_train=20), cut(tidy, max_train=10**6)
    assert len(capped["fit"]) + len(capped["calibration"]) == 20
    assert len(full["fit"]) + len(full["calibration"]) > 50
    assert np.array_equal(capped["test"].start, full["test"].start)
    assert full["fit"].start.max() < full["test"].start.min()


def test_forecasts_are_causal_and_reuse_only_identical_histories(windows):
    def predict(history):  # depends on every reading of both channels
        value = history[:, 0].sum(1) + 2 * history[:, 1].sum(1)
        return np.tile(value[:, None, None], (1, STEP, 3))

    clean, partner = windows.values["temp"], windows.values["rh"]
    s = make_scenarios(windows, "temp", 0)
    out_clean, out = forecast_all(predict, s["x"], partner, clean, s["window"], s["label"])
    for i in range(0, len(s["x"]), 7):
        for block in range(SCORED // STEP):
            origin = CONTEXT + block * STEP
            past = slice(origin - CONTEXT, origin)
            history = np.stack([s["x"][i, past], partner[s["window"][i], past]])[None]
            assert np.allclose(out[i, block * STEP : (block + 1) * STEP], predict(history)[0])
    assert out_clean.shape == (len(clean), SCORED, 3)


def test_forecast_features():
    x = np.zeros((1, WINDOW))
    x[0, CONTEXT + 20 :] = 3.0
    forecast = np.tile([-0.5, 0.0, 0.5], (1, SCORED, 1))
    f = forecast_features(x, forecast, 0.5)
    assert np.allclose(f["forecast_error"][0, 20:], 3) and np.allclose(f["forecast_score"][0, 20:], 2)
    assert np.isclose(f["forecast_mean"][0, 20], 2 / 12) and np.isclose(f["forecast_mean"][0, 31], 2)
