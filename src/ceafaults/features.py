"""Causal features of one possibly faulty channel, using the other channel as context.

Every feature at time t uses values up to t only. All inputs have shape (scenarios, WINDOW) and all
outputs cover the scored part, shape (scenarios, SCORED).
"""

import numpy as np
import pandas as pd

from .config import CONTEXT, PER_DAY, PER_HOUR


def _roll(x: np.ndarray, width: int, how: str) -> np.ndarray:
    rolling = pd.DataFrame(x.T).rolling(width, min_periods=2)
    result = rolling.std(ddof=0) if how == "std" else getattr(rolling, how)()
    return result.to_numpy().T


def _lag(x: np.ndarray, steps: int) -> np.ndarray:
    out = np.empty_like(x)
    out[:, :steps] = x[:, :1]
    out[:, steps:] = x[:, :-steps]
    return out


def run_length(x: np.ndarray) -> np.ndarray:
    """Number of consecutive steps, including this one, on which the value has not changed."""
    out = np.ones(x.shape)
    for t in range(1, x.shape[1]):
        out[:, t] = np.where(x[:, t] == x[:, t - 1], out[:, t - 1] + 1, 1)
    return out


def hampel(x: np.ndarray, width: int = PER_HOUR + 1, floor: float = 0.1) -> np.ndarray:
    """Distance from the trailing median, in scaled MAD units. The floor avoids division by zero."""
    median = _roll(x, width, "median")
    mad = _roll(np.abs(x - median), width, "median")
    return np.abs(x - median) / np.maximum(1.4826 * mad, floor)


def own_features(x: np.ndarray) -> dict:
    day = _lag(x, PER_DAY)
    return {
        "step": x - _lag(x, 1),
        "change_1h": x - _lag(x, PER_HOUR),
        "change_6h": x - _lag(x, 6 * PER_HOUR),
        "std_1h": _roll(x, PER_HOUR, "std"),
        "std_6h": _roll(x, 6 * PER_HOUR, "std"),
        "std_24h": _roll(x, PER_DAY, "std"),
        "run_length": np.minimum(run_length(x), PER_DAY),
        "minus_day_ago": x - day,
        "minus_day_ago_1h": _roll(x - day, PER_HOUR, "mean"),
        "minus_median_24h": x - _roll(x, PER_DAY, "median"),
        "hampel": np.minimum(hampel(x), 100),
    }


def partner_features(p: np.ndarray) -> dict:
    return {
        "partner_step": p - _lag(p, 1),
        "partner_change_1h": p - _lag(p, PER_HOUR),
        "partner_change_6h": p - _lag(p, 6 * PER_HOUR),
        "partner_std_1h": _roll(p, PER_HOUR, "std"),
        "partner_std_6h": _roll(p, 6 * PER_HOUR, "std"),
        "partner_minus_day_ago": p - _lag(p, PER_DAY),
        "partner_minus_median_24h": p - _roll(p, PER_DAY, "median"),
    }


def partner_levels(p: np.ndarray) -> dict:
    """Inputs of the cross-sensor regression: the partner's level now and in the recent past."""
    return {
        "level": p,
        **{f"lag_{h}h": _lag(p, h * PER_HOUR) for h in (1, 3, 6, 24)},
        "mean_24h": _roll(p, PER_DAY, "mean"),
        "std_24h": _roll(p, PER_DAY, "std"),
    }


def local_ridge_score(x: np.ndarray, p: np.ndarray, hour: np.ndarray, penalty: float = 10.0) -> np.ndarray:
    """Residual of a small ridge model fitted on each window's own history. Needs no training data."""
    angle = 2 * np.pi * hour / 24
    columns = [p, _lag(p, PER_HOUR), _lag(p, 3 * PER_HOUR)]
    columns += [f(k * angle) for k in (1, 2) for f in (np.sin, np.cos)]
    design = np.stack(columns, -1)
    skip = 3 * PER_HOUR  # the lags are not defined before this
    history = design[:, skip:CONTEXT]
    mean, scale = history.mean(1, keepdims=True), history.std(1, keepdims=True) + 1e-6
    z = (design - mean) / scale
    z_history = z[:, skip:CONTEXT]
    level = x[:, skip:CONTEXT].mean(1, keepdims=True)
    gram = np.einsum("sti,stj->sij", z_history, z_history) + penalty * np.eye(z.shape[-1])
    target = np.einsum("sti,st->si", z_history, x[:, skip:CONTEXT] - level)
    weights = np.linalg.solve(gram, target[..., None])[..., 0]
    residual = x - level - np.einsum("sti,si->st", z, weights)
    spread = residual[:, skip:CONTEXT].std(1, keepdims=True)
    return (np.abs(residual) / np.maximum(spread, 0.1))[:, CONTEXT:]


def stack(features: dict) -> np.ndarray:
    return np.stack([v[:, CONTEXT:] for v in features.values()], -1).astype(np.float32)
