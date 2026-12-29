"""Week 5: how much do a few days from the new greenhouse help?

Design: docs/week-5-adaptation.md. Report: scripts/report_adaptation.py
"""

import os
import pickle
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")

import numpy as np
import pandas as pd
from training_size import sample

from ceafaults.config import CHANNELS, FACILITIES, NOMINAL_FPR, PARTNER, SEED
from ceafaults.detectors import Supervised
from ceafaults.evaluate import evaluate, threshold_from
from ceafaults.faults import make_scenarios
from ceafaults.windows import concat, cut

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "data/adaptation"
LENGTHS = (1, 2, 4, 8)  # windows of four days
SOURCE_WINDOWS = 144
REPEATS = 5


def blocks(target: str) -> list:
    """All runs of eight windows from one unit in the training period, without long recording gaps."""
    parts = cut(pd.read_parquet(ROOT / f"data/tidy/{target}.parquet"), max_train=10**6)
    past = concat([parts["fit"], parts["calibration"]])
    longest, found = max(LENGTHS), []
    for unit in np.unique(past.unit):
        index = np.flatnonzero(past.unit == unit)
        index = index[np.argsort(past.start[index])]
        for first in range(len(index) - longest + 1):
            block = index[first : first + longest]
            span = (past.start[block[-1]] - past.start[block[0]]) / np.timedelta64(1, "D") + 4
            if span <= 2 * 4 * longest:
                found.append(past.take(block))
    return found


def fit(source, days, channel, seed, balanced: bool):
    """Train on both sets. `balanced` gives the new days half of the total weight."""
    weights = np.ones(len(source) + len(days))
    if balanced:
        weights[len(source) :] = len(source) / len(days)
    return Supervised().fit(concat([source, days]), channel, seed, 1, weights)


def cross_fitted_threshold(source, days, channel, seed) -> float:
    half = np.arange(len(days)) < len(days) // 2
    scores = []
    for held in (half, ~half):
        model = fit(source, days.take(~held), channel, seed, balanced=True)
        out = days.take(held)
        scores.append(model.score(out.values[channel], out.values[PARTNER[channel]], out.hour).ravel())
    return float(np.quantile(np.concatenate(scores), 1 - NOMINAL_FPR))


def job(target: str, channel: str, repeat: int) -> float:
    begin = time.time()
    windows = {f: pickle.loads((ROOT / f"data/windows/{f}.pkl").read_bytes()) for f in FACILITIES}
    others = [f for f in FACILITIES if f != target]
    test, seed = windows[target]["test"], SEED + 100 * repeat
    scenarios = make_scenarios(test, channel, SEED)
    # Same draw as in training_size.py, so `source` repeats its 144-window result exactly.
    rng = np.random.default_rng([seed, SOURCE_WINDOWS])
    source = concat([sample(windows[f]["fit"], SOURCE_WINDOWS // len(others), rng) for f in others])
    calibration = concat([windows[f]["calibration"] for f in others])
    available = blocks(target)
    order = np.random.default_rng(SEED).permutation(len(available))
    block = available[order[repeat]]

    rows, alarms = [], []

    def record(detector, thresholds, length):
        r, a = evaluate(detector, thresholds, test, channel, scenarios)
        rows.append(pd.DataFrame(r).assign(length=length))
        alarms.append(pd.DataFrame(a).assign(length=length))

    base = Supervised().fit(source, channel, seed, 1)
    thresholds = {"source": threshold_from(base, calibration, channel)}
    for length in LENGTHS:
        days = block.take(np.arange(length))
        thresholds[f"source_reset_{length}"] = threshold_from(base, days, channel)
    record(base, thresholds, 0)
    for length in LENGTHS:
        days = block.take(np.arange(length))
        # Without a usable threshold, only the matched metric is reported: the placeholder flags nothing.
        usable = cross_fitted_threshold(source, days, channel, seed) if length > 1 else np.inf
        record(fit(source, days, channel, seed, balanced=True), {"weighted": usable}, length)
        record(fit(source, days, channel, seed, balanced=False), {"pooled": np.inf}, length)
        record(Supervised().fit(days, channel, seed, 1), {"own_only": np.inf}, length)
    start = str(block.start[0])[:10]
    tags = {"facility": target, "channel": channel, "repeat": repeat, "block_start": start}
    tags["block_unit"] = str(block.unit[0])
    for name, frames in (("scenarios", rows), ("alarms", alarms)):
        path = RUNS / f"{name}-{target}-{channel}-{repeat}.parquet"
        pd.concat(frames).assign(**tags).to_parquet(path, index=False)
    return time.time() - begin


if __name__ == "__main__":
    RUNS.mkdir(parents=True, exist_ok=True)
    print({f: len(blocks(f)) for f in FACILITIES}, flush=True)
    if "--count" in sys.argv:
        sys.exit()
    with ProcessPoolExecutor() as pool:
        jobs = {
            pool.submit(job, f, c, r): (f, c, r) for r in range(REPEATS) for f in FACILITIES for c in CHANNELS
        }
        for done in as_completed(jobs):
            print(*jobs[done], f"{done.result():.0f}s", flush=True)
