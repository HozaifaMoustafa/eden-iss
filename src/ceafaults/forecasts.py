"""Causal block forecasts for clean windows and fault scenarios, and the features made from them."""

import numpy as np

from .config import CONTEXT, PER_HOUR, SCORED

STEP = 2 * PER_HOUR
QUANTILES = [0.1, 0.5, 0.9]


def forecast_all(predict, x, partner, clean, window, label) -> tuple[np.ndarray, np.ndarray]:
    """Forecast the scored part of every clean window and of every scenario.

    `predict(history)` maps (n, 2, CONTEXT) to (n, STEP, 3). A scenario reuses the clean forecast as long
    as its history holds no faulty reading, because the two histories are then identical.
    """
    origins = np.arange(CONTEXT, CONTEXT + SCORED, STEP)
    jobs = [np.stack([clean[:, o - CONTEXT : o], partner[:, o - CONTEXT : o]], 1) for o in origins]
    out_clean = np.stack(np.split(predict(np.concatenate(jobs)), len(origins)), 1)
    out_clean = out_clean.reshape(len(clean), SCORED, len(QUANTILES))
    out = out_clean[window].copy()
    touched = [(s, o) for s in range(len(x)) for o in origins if label[s, o - CONTEXT : o].any()]
    if touched:
        history = np.stack(
            [np.stack([x[s, o - CONTEXT : o], partner[window[s], o - CONTEXT : o]]) for s, o in touched]
        )
        for (s, o), block in zip(touched, predict(history)):
            out[s, o - CONTEXT : o - CONTEXT + STEP] = block
    return out_clean, out


def forecast_features(x, forecast, resolution: float) -> dict:
    """`x` is a full window; `forecast` covers its scored part."""
    low, middle, high = np.moveaxis(forecast, -1, 0)
    error = x[:, CONTEXT:] - middle
    scaled = error / (high - low + resolution)
    total = np.cumsum(scaled, axis=1)
    lagged = np.pad(total, ((0, 0), (PER_HOUR, 0)))[:, :-PER_HOUR]
    count = np.minimum(np.arange(1, SCORED + 1), PER_HOUR)
    return {
        "forecast_error": error,
        "forecast_score": np.abs(scaled),
        "forecast_mean": (total - lagged) / count,
    }
