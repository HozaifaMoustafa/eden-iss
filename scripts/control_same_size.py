"""Control added after week 3: `lofo` trains on about four times more windows than `within`.

This repeats the supervised `lofo` runs with 12 windows from each of the four sources (48 in total),
the same number that `within` uses.
"""

import dataclasses
import pickle
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from ceafaults.config import CHANNELS, FACILITIES, SEED
from ceafaults.detectors import Supervised
from ceafaults.evaluate import evaluate, threshold_from
from ceafaults.faults import make_scenarios
from ceafaults.windows import concat

ROOT = Path(__file__).resolve().parents[1]
PER_SOURCE = 12


def thin(windows, count: int):
    """Keep `count` windows spread evenly over time."""
    keep = np.linspace(0, len(windows) - 1, count).round().astype(int)
    changes = {}
    for field in dataclasses.fields(windows):
        value = getattr(windows, field.name)
        if isinstance(value, dict):
            changes[field.name] = {k: v[keep] for k, v in value.items()}
        elif isinstance(value, np.ndarray) and len(value) == len(windows):
            changes[field.name] = value[keep]
    return dataclasses.replace(windows, **changes)


def job(case):
    target, channel = case
    windows = {f: pickle.loads((ROOT / f"data/windows/{f}.pkl").read_bytes()) for f in FACILITIES}
    others = [f for f in FACILITIES if f != target]
    fit = concat([thin(windows[f]["fit"], PER_SOURCE) for f in others])
    calibration = concat([windows[f]["calibration"] for f in others])
    test = windows[target]["test"]
    detector = Supervised().fit(fit, channel, SEED, 1)
    threshold = {"lofo_same_size": threshold_from(detector, calibration, channel)}
    rows, alarms = evaluate(detector, threshold, test, channel, make_scenarios(test, channel, SEED))
    table = pd.DataFrame(rows).groupby("setting")[["f1", "auc"]].mean()
    table["fpr"] = pd.DataFrame(alarms).groupby("setting")["fpr"].mean()
    return table.assign(facility=target, channel=channel, fit_windows=len(fit)).reset_index()


if __name__ == "__main__":
    with ProcessPoolExecutor() as pool:
        result = pd.concat(pool.map(job, [(f, c) for f in FACILITIES for c in CHANNELS]))
    result = result.groupby(["setting", "facility"], sort=False)[["fit_windows", "f1", "auc", "fpr"]].mean()
    result.round(3).to_csv(ROOT / "results/control_same_size.csv")
    print(result.round(3).to_string(), "\n", result.groupby("setting").mean().round(3).to_string())
