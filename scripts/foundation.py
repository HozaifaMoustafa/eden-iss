"""Week 5: compare the forecast-based detectors with the earlier ones. Run scripts/forecast.py first.

Design: docs/week-5-foundation-model.md. Report: scripts/report_foundation.py
"""

import os
import pickle
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")

import lightgbm as lgb
import numpy as np
import pandas as pd

from ceafaults.config import CHANNELS, CONTEXT, FACILITIES, NOMINAL_FPR, PARTNER, RESOLUTION, SEED
from ceafaults.detectors import LGB_PARAMS, DayDifference, LocalRidge, Supervised
from ceafaults.evaluate import evaluate, evaluate_scores
from ceafaults.faults import make_scenarios
from ceafaults.forecasts import forecast_features

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "data/foundation"
REPEATS = 5
SIZES = {"within": 36, "lofo": 144}


def load(facility: str, part: str, channel: str) -> dict:
    """Features of the clean windows and of the scenarios, without and with the forecast."""
    windows = pickle.loads((ROOT / f"data/windows/{facility}.pkl").read_bytes())[part]
    saved = np.load(ROOT / f"data/forecasts/{facility}-{part}-{channel}.npz")
    partner, out = windows.values[PARTNER[channel]], {"windows": windows}
    pieces = {"clean": (windows.values[channel], partner, saved["clean"])}
    if part != "calibration":
        seed = SEED if part == "test" else SEED + 1 + FACILITIES.index(facility)
        s = make_scenarios(windows, channel, seed, **({} if part == "test" else {"severities": None}))
        out["scenarios"] = s
        pieces["faulty"] = (s["x"], partner[s["window"]], saved["faulty"])
    for name, (x, other, forecast) in pieces.items():
        extra = forecast_features(x, forecast, RESOLUTION[channel])
        out[name] = np.concatenate(
            [Supervised.features(x, other), np.stack(list(extra.values()), axis=-1)], axis=-1
        ).astype("float32")
        out[f"{name}_score"] = extra["forecast_score"]
    return out


def train(parts: list, picks: list, columns: slice, seed: int):
    x, y = [], []
    for part, pick in zip(parts, picks, strict=True):
        keep = np.isin(part["scenarios"]["window"], pick)
        x.append(part["faulty"][keep][:, ::3, columns])
        y.append(part["scenarios"]["label"][keep][:, CONTEXT:][:, ::3])
    x, y = np.concatenate(x), np.concatenate(y)
    model = lgb.LGBMClassifier(**LGB_PARAMS, random_state=seed, n_jobs=1)
    model.fit(x.reshape(-1, x.shape[-1]), y.ravel())

    def score(features):
        flat = features[..., columns].reshape(-1, x.shape[-1])
        return model.predict_proba(flat)[:, 1].reshape(features.shape[:2])

    return score


def job(target: str, channel: str, repeat: int) -> float:
    begin, seed = time.time(), SEED + 100 * repeat
    others = [f for f in FACILITIES if f != target]
    test = load(target, "test", channel)
    fit = {f: load(f, "fit", channel) for f in FACILITIES}
    calibration = {f: load(f, "calibration", channel) for f in FACILITIES}
    plain = test["clean"].shape[-1] - 3
    rows, alarms = [], []

    def record(name, setting, result):
        r, a = result
        for frames, frame in ((rows, r), (alarms, a)):
            frames.append(pd.DataFrame(frame).assign(detector=name, trained_on=setting))

    def quantile(parts):
        return float(np.quantile(np.concatenate([p.ravel() for p in parts]), 1 - NOMINAL_FPR))

    if repeat == 0:  # nothing random in these
        clean, faulty = test["clean_score"], test["faulty_score"]
        thresholds = {
            "lofo": quantile([calibration[f]["clean_score"] for f in others]),
            "within": quantile([calibration[target]["clean_score"]]),
        }
        record("foundation", "none", evaluate_scores(clean, faulty, thresholds, test["scenarios"]))
        for cls in (DayDifference, LocalRidge):
            result = evaluate(cls(), {"none": np.inf}, test["windows"], channel, test["scenarios"])
            record(cls.name, "none", result)
    for setting, names in (("within", [target]), ("lofo", others)):
        rng = np.random.default_rng([seed, SIZES[setting]])
        each = SIZES[setting] // len(names)
        picks = [rng.choice(len(fit[f]["windows"]), each, replace=False) for f in names]
        for name, columns in (("supervised", slice(0, plain)), ("supervised_plus", slice(None))):
            score = train([fit[f] for f in names], picks, columns, seed)
            threshold = quantile([score(calibration[f]["clean"]) for f in names])
            scores = score(test["clean"]), score(test["faulty"])
            record(name, setting, evaluate_scores(*scores, {setting: threshold}, test["scenarios"]))
    tags = {"facility": target, "channel": channel, "repeat": repeat}
    for name, frames in (("scenarios", rows), ("alarms", alarms)):
        path = RUNS / f"{name}-{target}-{channel}-{repeat}.parquet"
        pd.concat(frames).assign(**tags).to_parquet(path, index=False)
    return time.time() - begin


if __name__ == "__main__":
    RUNS.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor() as pool:
        jobs = {
            pool.submit(job, f, c, r): (f, c, r) for r in range(REPEATS) for f in FACILITIES for c in CHANNELS
        }
        for done in as_completed(jobs):
            print(*jobs[done], f"{done.result():.0f}s", flush=True)
