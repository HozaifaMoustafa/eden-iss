"""Cut the tidy tables into non-overlapping windows with a time-based train/test split."""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .config import (
    CALIBRATION_EVERY,
    CHANNELS,
    MAX_TEST_WINDOWS,
    MAX_TRAIN_WINDOWS,
    MIN_COVERAGE,
    PER_HOUR,
    RESOLUTION,
    TRAIN_SHARE,
    WINDOW,
)


@dataclass
class Windows:
    """`values[channel]` has shape (windows, WINDOW). `hour` is the hour of day of every point."""

    values: dict
    hour: np.ndarray
    unit: np.ndarray
    start: np.ndarray

    def __len__(self) -> int:
        return len(self.start)

    def take(self, index) -> "Windows":
        return Windows(
            {c: v[index] for c, v in self.values.items()},
            self.hour[index],
            self.unit[index],
            self.start[index],
        )


def concat(parts: list) -> Windows:
    return Windows(
        {c: np.concatenate([p.values[c] for p in parts]) for c in CHANNELS},
        *(np.concatenate([getattr(p, a) for p in parts]) for a in ("hour", "unit", "start")),
    )


def to_grid(values: np.ndarray, channel: str) -> np.ndarray:
    return np.round(values / RESOLUTION[channel]) * RESOLUTION[channel]


def _spread(count: int, limit: int) -> np.ndarray:
    """Evenly spaced picks, so that a cap never keeps only one season."""
    return (
        np.arange(count)
        if count <= limit
        else np.unique(np.linspace(0, count - 1, limit).round().astype(int))
    )


def cut(tidy: pd.DataFrame, max_train: int = MAX_TRAIN_WINDOWS) -> dict:
    """Return {'fit', 'calibration', 'test'} windows for one facility.

    The split date is shared by all units, so units recorded side by side cannot leak across it.
    """
    start, end = tidy["time"].min(), tidy["time"].max()
    split = start + (end - start) * TRAIN_SHARE
    rows = []
    for unit, group in tidy.groupby("unit", sort=True):
        frame = group.set_index("time")[CHANNELS]
        frame = frame.interpolate(limit=PER_HOUR // 2, limit_area="inside")
        data, times = frame.to_numpy(float), frame.index
        raw_ok = group[CHANNELS].notna().to_numpy()
        for offset in range(0, len(frame) - WINDOW + 1, WINDOW):
            piece = slice(offset, offset + WINDOW)
            first, last = times[offset], times[offset + WINDOW - 1]
            if first <= split <= last or raw_ok[piece].mean(axis=0).min() < MIN_COVERAGE:
                continue
            if not np.isfinite(data[piece]).all():
                continue
            hour = np.asarray(times[piece].hour + times[piece].minute / 60)
            rows.append((unit, first, last < split, data[piece], hour))
    out = {}
    for name, wanted, limit in (("train", True, max_train), ("test", False, MAX_TEST_WINDOWS)):
        chosen = sorted((r for r in rows if r[2] == wanted), key=lambda r: (r[1], r[0]))
        chosen = [chosen[i] for i in _spread(len(chosen), limit)]
        stack = np.stack([r[3] for r in chosen])
        out[name] = Windows(
            {c: to_grid(stack[:, :, i], c) for i, c in enumerate(CHANNELS)},
            np.stack([r[4] for r in chosen]),
            np.array([r[0] for r in chosen]),
            np.array([r[1] for r in chosen], dtype="datetime64[ns]"),
        )
    train = out.pop("train")
    held = np.arange(len(train)) % CALIBRATION_EVERY == CALIBRATION_EVERY - 1
    out["fit"], out["calibration"] = train.take(~held), train.take(held)
    return out
