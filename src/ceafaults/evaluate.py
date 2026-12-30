"""Score detectors on injected faults in the within, lofo and lofo_recal settings."""

import numpy as np
import pandas as pd

from .config import CONTEXT, NOMINAL_FPR, PARTNER, SEED
from .faults import make_scenarios


def auc_against(clean_sorted: np.ndarray, positives: np.ndarray) -> float:
    """Probability that a faulty point scores higher than a clean one, with ties counted as half."""
    below = np.searchsorted(clean_sorted, positives, "left")
    upto = np.searchsorted(clean_sorted, positives, "right")
    return float((below + upto).mean() / (2 * len(clean_sorted)))


def scenario_metrics(flags: np.ndarray, label: np.ndarray) -> dict:
    hit = int((flags & label).sum())
    flagged, faulty = int(flags.sum()), int(label.sum())
    return {
        "precision": hit / flagged if flagged else 0.0,
        "recall": hit / faulty,
        "f1": 2 * hit / (flagged + faulty),
        "event": float(hit > 0),
    }


def _score_clean(detector, windows, channel):
    return detector.score(windows.values[channel], windows.values[PARTNER[channel]], windows.hour)


def threshold_from(detector, windows, channel) -> float:
    return (
        0.5
        if detector.binary
        else float(np.quantile(_score_clean(detector, windows, channel), 1 - NOMINAL_FPR))
    )


def evaluate(detector, thresholds: dict, test, channel: str, scenarios: dict) -> tuple[list, list]:
    """`thresholds` maps a setting name to a threshold. Returns per-scenario and per-clean-window rows."""
    clean = _score_clean(detector, test, channel)
    index = scenarios["window"]
    scores = detector.score(scenarios["x"], test.values[PARTNER[channel]][index], test.hour[index])
    return evaluate_scores(clean, scores, thresholds, scenarios, detector.binary)


def evaluate_scores(clean, scores, thresholds: dict, scenarios: dict, binary: bool = False) -> tuple:
    """`clean` has one row per test window and `scores` one row per scenario."""
    clean_sorted = np.sort(clean.ravel())
    index = scenarios["window"]
    labels = scenarios["label"][:, CONTEXT:]
    rows, alarms = [], []
    if not binary:
        # Not deployable: uses the test windows to compare detectors at exactly the same false alarm rate.
        first = next(iter(thresholds))
        thresholds = {**thresholds, f"{first}_matched": float(np.quantile(clean, 1 - NOMINAL_FPR))}
    for setting, threshold in thresholds.items():
        clean_flags = clean > threshold
        for w in range(len(clean)):
            alarms.append({"setting": setting, "window": w, "fpr": clean_flags[w].mean()})
        flags = scores > threshold
        for s in range(len(scores)):
            rows.append(
                {
                    "setting": setting,
                    "window": index[s],
                    "fault": scenarios["fault"][s],
                    "severity": scenarios["severity"][s],
                    "auc": auc_against(clean_sorted, scores[s][labels[s]]),
                    # Hit rate the same alarms would get on the clean window, by luck alone.
                    "event_by_chance": float((clean_flags[index[s]] & labels[s]).any()),
                    **scenario_metrics(flags[s], labels[s]),
                }
            )
    return rows, alarms


def run_target(target: str, channel: str, windows: dict, make_detector, threads: int = 1) -> tuple:
    """Run one detector on one target facility and channel, in every setting that applies to it."""
    from .windows import concat

    test = windows[target]["test"]
    scenarios = make_scenarios(test, channel, SEED)
    own = windows[target]
    others = [f for f in windows if f != target]
    source_fit = concat([windows[f]["fit"] for f in others])
    source_calibration = concat([windows[f]["calibration"] for f in others])
    unlabeled_target = concat([own["fit"], own["calibration"]])
    rows, alarms = [], []

    detector = make_detector().fit(own["fit"], channel, SEED, threads)
    r, a = evaluate(
        detector, {"within": threshold_from(detector, own["calibration"], channel)}, test, channel, scenarios
    )
    rows, alarms = rows + r, alarms + a

    detector = make_detector().fit(source_fit, channel, SEED, threads)
    thresholds = {
        "lofo": threshold_from(detector, source_calibration, channel),
        "lofo_recal": threshold_from(detector, unlabeled_target, channel),
    }
    r, a = evaluate(detector, thresholds, test, channel, scenarios)
    rows, alarms = rows + r, alarms + a
    tags = {"facility": target, "channel": channel, "detector": detector.name}
    return pd.DataFrame(rows).assign(**tags), pd.DataFrame(alarms).assign(**tags)
