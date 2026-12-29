"""Week 3: run the detectors on every target facility and channel.

Usage: python scripts/run_benchmark.py [--only NAME ...] [--data DIR] [--workers N]
"""

import argparse
import os
import pickle
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")

import pandas as pd

from ceafaults.config import CHANNELS, FACILITIES, FAULTS
from ceafaults.detectors import DETECTORS, Supervised
from ceafaults.evaluate import run_target

ROOT = Path(__file__).resolve().parents[1]


def job(name: str, target: str, channel: str, data: Path):
    windows = {}
    for facility in FACILITIES:
        with open(data / "windows" / f"{facility}.pkl", "rb") as handle:
            windows[facility] = pickle.load(handle)
    begin = time.time()
    if name.startswith("supervised_without_"):
        # Trained without one fault type and scored on that type only.
        fault = name.removeprefix("supervised_without_")
        rows, alarms = run_target(target, channel, windows, lambda: Supervised(exclude=fault))
        rows = rows[rows["fault"] == fault].assign(detector="supervised_unseen_fault")
        return name, target, channel, rows, alarms.iloc[:0], time.time() - begin
    detector = next(d for d in DETECTORS if d.name == name)
    return name, target, channel, *run_target(target, channel, windows, detector), time.time() - begin


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    names = [d.name for d in DETECTORS] + [f"supervised_without_{f}" for f in FAULTS]
    parser.add_argument("--only", nargs="*", default=names, choices=names)
    parser.add_argument("--data", type=Path, default=ROOT / "data")
    parser.add_argument("--workers", type=int, default=os.cpu_count())
    args = parser.parse_args()
    out = args.data / "runs"
    out.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(args.workers) as pool:
        jobs = [pool.submit(job, n, t, c, args.data) for n in args.only for t in FACILITIES for c in CHANNELS]
        for done in as_completed(jobs):
            name, target, channel, rows, alarms, seconds = done.result()
            for frame, kind in ((rows, "scenarios"), (alarms, "alarms")):
                path = out / f"{kind}-{name}-{target}-{channel}.parquet"
                frame = frame.astype({"window": "int32"}) if len(frame) else pd.DataFrame(frame)
                frame.to_parquet(path, index=False)
            print(f"{name:32s} {target:10s} {channel:5s} {seconds:6.1f}s", flush=True)
