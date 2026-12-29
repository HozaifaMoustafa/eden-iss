"""Inject labeled faults into the scored part of clean windows."""

import numpy as np

from .config import (
    AMPLITUDE,
    CONTEXT,
    FAULTS,
    LIMITS,
    PER_DAY,
    PER_HOUR,
    RESOLUTION,
    SCORED,
    SEVERITIES,
    SPIKE_SHARE,
    STUCK_HOURS,
    WINDOW,
)
from .windows import to_grid

# A frozen sensor is only a fault with consequences if the true signal moved meanwhile.
MIN_MOVEMENT = {"temp": 0.5, "rh": 2.0}


def _shift(clean: np.ndarray, offset: np.ndarray, channel: str, rng) -> np.ndarray:
    """Add an offset with a random sign, using the other sign if the range limit would hide the fault."""
    low, high = LIMITS[channel]
    sign = rng.choice([-1.0, 1.0])
    for candidate in (sign, -sign):
        faulty = np.clip(clean + candidate * offset, low, high)
        if np.abs(faulty - clean).sum() >= 0.75 * np.abs(offset).sum():
            return faulty
    return faulty


def inject(clean: np.ndarray, channel: str, fault: str, severity: int, rng) -> tuple | None:
    """Return (faulty window, label) or None if this window cannot show the fault.

    `severity` is 0, 1 or 2. Labels are True exactly on the corrupted points.
    """
    x, label = clean.copy(), np.zeros(WINDOW, bool)
    if fault in ("bias", "drift"):
        length = PER_DAY
        start = CONTEXT + rng.integers(PER_HOUR, SCORED - length)
        part = slice(start, start + length)
        amplitude = AMPLITUDE[fault][channel][severity]
        offset = np.full(length, amplitude) if fault == "bias" else np.linspace(0, amplitude, length + 1)[1:]
        x[part] = _shift(clean[part], offset, channel, rng)
        label[part] = True
    elif fault in ("stuck", "quasi_stuck"):
        length = STUCK_HOURS[severity] * PER_HOUR
        for _ in range(20):
            start = CONTEXT + rng.integers(PER_HOUR, SCORED - length)
            part = slice(start, start + length)
            if np.ptp(clean[part]) >= MIN_MOVEMENT[channel]:
                break
        else:
            return None
        x[part] = clean[start]
        if fault == "quasi_stuck":
            x[part] += rng.choice([-1, 0, 1], length) * RESOLUTION[channel]
            x[part] = np.clip(x[part], *LIMITS[channel])
        label[part] = True
    elif fault == "spike":
        count = max(1, round(SPIKE_SHARE[severity] * SCORED))
        where = CONTEXT + rng.choice(SCORED, count, replace=False)
        size = np.full(1, AMPLITUDE[fault][channel][severity])
        for position in where:
            x[position : position + 1] = _shift(clean[position : position + 1], size, channel, rng)
        label[where] = True
    elif fault == "noise":
        length = 6 * PER_HOUR
        start = CONTEXT + rng.integers(PER_HOUR, SCORED - length)
        part = slice(start, start + length)
        noise = rng.normal(0, AMPLITUDE[fault][channel][severity], length)
        x[part] = np.clip(clean[part] + noise, *LIMITS[channel])
        label[part] = True
    else:
        raise ValueError(f"unknown fault: {fault}")
    x[label] = to_grid(x[label], channel)
    return x, label


def make_scenarios(windows, channel: str, seed: int, severities=(0, 1, 2)) -> dict:
    """Inject every fault at the given severities into every window.

    With `severities=None`, one random severity is drawn per window and fault (used for training).
    """
    rng = np.random.default_rng(seed)
    rows = {k: [] for k in ("x", "label", "window", "fault", "severity")}
    for index in range(len(windows)):
        for fault in FAULTS:
            for severity in severities if severities is not None else [int(rng.integers(3))]:
                result = inject(windows.values[channel][index], channel, fault, severity, rng)
                if result is None:
                    continue
                for key, value in zip(rows, (*result, index, fault, SEVERITIES[severity])):
                    rows[key].append(value)
    return {k: np.array(v) for k, v in rows.items()}
