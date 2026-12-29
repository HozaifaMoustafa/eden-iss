"""Week 5: separate the effect of training size from the effect of an unseen facility.

Design: docs/week-5-training-size.md. Report: scripts/report_training_size.py
"""

import argparse
import os
import pickle
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")

import numpy as np
import pandas as pd

from ceafaults.config import CHANNELS, FACILITIES, SEED
from ceafaults.detectors import CrossSensor, Forest, Supervised
from ceafaults.evaluate import evaluate, threshold_from
from ceafaults.faults import make_scenarios
from ceafaults.windows import concat

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "data/training_size"
DETECTORS = {d.name: d for d in (Supervised, Forest, CrossSensor)}
SIZES = {"within": (12, 24, 36), "lofo": (12, 24, 36, 144)}
REPEATS = 5


def sample(windows, count: int, rng):
    return windows.take(np.sort(rng.choice(len(windows), count, replace=False)))


def job(name: str, target: str, channel: str, repeat: int) -> float:
    begin = time.time()
    windows = {f: pickle.loads((ROOT / f"data/windows/{f}.pkl").read_bytes()) for f in FACILITIES}
    others = [f for f in FACILITIES if f != target]
    own, test = windows[target], windows[target]["test"]
    calibration = {
        "within": own["calibration"],
        "lofo": concat([windows[f]["calibration"] for f in others]),
    }
    scenarios = make_scenarios(test, channel, SEED)
    seed = SEED + 100 * repeat
    rows, alarms = [], []
    for setting, sizes in SIZES.items():
        for size in sizes:
            rng = np.random.default_rng([seed, size])
            if setting == "within":
                fit = sample(own["fit"], size, rng)
            else:
                fit = concat([sample(windows[f]["fit"], size // len(others), rng) for f in others])
            detector = DETECTORS[name]().fit(fit, channel, seed, 1)
            threshold = {setting: threshold_from(detector, calibration[setting], channel)}
            r, a = evaluate(detector, threshold, test, channel, scenarios)
            rows.append(pd.DataFrame(r).assign(size=len(fit)))
            alarms.append(pd.DataFrame(a).assign(size=len(fit)))
    tags = {"detector": name, "facility": target, "channel": channel, "repeat": repeat}
    stem = f"{name}-{target}-{channel}-{repeat}.parquet"
    pd.concat(rows).assign(**tags).to_parquet(RUNS / f"scenarios-{stem}", index=False)
    pd.concat(alarms).assign(**tags).to_parquet(RUNS / f"alarms-{stem}", index=False)
    return time.time() - begin


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", nargs="*", default=list(DETECTORS), choices=list(DETECTORS))
    parser.add_argument("--repeats", nargs="*", type=int, default=list(range(REPEATS)))
    args = parser.parse_args()
    RUNS.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor() as pool:
        jobs = {
            pool.submit(job, n, f, c, r): (n, f, c, r)
            for n in args.only
            for r in args.repeats
            for f in FACILITIES
            for c in CHANNELS
        }
        for done in as_completed(jobs):
            print(*jobs[done], f"{done.result():.1f}s", flush=True)
