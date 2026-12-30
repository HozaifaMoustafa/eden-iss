"""Summarize the foundation model experiment. The design is in docs/week-5-foundation-model.md."""

from pathlib import Path

import pandas as pd
from report import CELL, bootstrap_macro, interval, macro

from ceafaults.config import FACILITIES

ROOT = Path(__file__).resolve().parents[1]
RUNS, OUT = ROOT / "data/foundation", ROOT / "results"
KEYS = ["detector", "trained_on", "facility"]
COMPARISONS = {
    "1a foundation - local_ridge": (("foundation", "none"), ("local_ridge", "none")),
    "1b foundation - day_difference": (("foundation", "none"), ("day_difference", "none")),
    "2 foundation - supervised lofo": (("foundation", "none"), ("supervised", "lofo")),
    "3 plus - supervised, lofo": (("supervised_plus", "lofo"), ("supervised", "lofo")),
    "plus - supervised, within": (("supervised_plus", "within"), ("supervised", "within")),
}


def read(kind: str) -> pd.DataFrame:
    frame = pd.concat([pd.read_parquet(p) for p in sorted(RUNS.glob(f"{kind}-*.parquet"))])
    return frame.assign(matched=frame["setting"].str.endswith("_matched")).reset_index(drop=True)


def main() -> None:
    rows, alarms = read("scenarios"), read("alarms")
    print(rows.groupby(KEYS[:2])["repeat"].nunique().to_string(), "\n")
    matched = rows[rows["matched"]]
    scores = matched.groupby([*KEYS, "window", *CELL])[["f1", "auc"]].mean().reset_index()
    draws, table = {}, []
    for key, part in scores.groupby(KEYS):
        for metric in ("f1", "auc"):
            draws[(*key, metric)] = bootstrap_macro(part, metric, part["window"])
        table.append((*key, macro(part, "f1"), macro(part, "auc")))
    table = pd.DataFrame(table, columns=[*KEYS, "f1_matched", "auc"])
    table.round(4).to_csv(OUT / "foundation.csv", index=False)
    print(table.groupby(KEYS[:2])[["f1_matched", "auc"]].mean().round(3).to_string(), "\n")
    print(table.pivot_table(index=KEYS[:2], columns="facility", values="f1_matched").round(3), "\n")

    usable = alarms[~alarms["matched"] & ~alarms["detector"].isin(["local_ridge", "day_difference"])]
    keys = ["detector", "trained_on", "setting"]
    false = usable.groupby([*keys, "facility"])["fpr"].mean().rename("fpr").reset_index()
    false["f1"] = (
        rows[~rows["matched"]].groupby([*keys, "facility", *CELL])["f1"].mean()
        .groupby([*keys, "facility"]).mean().reindex(pd.MultiIndex.from_frame(false[[*keys, "facility"]]))
        .to_numpy()
    )  # fmt: skip
    false.rename(columns={"setting": "threshold_from"}).round(4).to_csv(
        OUT / "foundation_alarms.csv", index=False
    )
    print(false.groupby(keys)[["fpr", "f1"]].mean().round(3).to_string())
    print(false.pivot_table(index=keys, columns="facility", values="fpr").round(3), "\n")

    point = table.set_index(KEYS).rename(columns={"f1_matched": "f1"})
    effects = []
    for facility in FACILITIES:
        for metric in ("f1", "auc"):
            for name, (a, b) in COMPARISONS.items():
                value = point.loc[(*a, facility), metric] - point.loc[(*b, facility), metric]
                sample = draws[(*a, facility, metric)] - draws[(*b, facility, metric)]
                effects.append((name, metric, facility, value, *interval(sample)))
            # How much smaller is the loss from moving to an unseen facility?
            loss, sample = {}, {}
            for d in ("supervised", "supervised_plus"):
                loss[d] = (
                    point.loc[(d, "within", facility), metric] - point.loc[(d, "lofo", facility), metric]
                )
                sample[d] = draws[(d, "within", facility, metric)] - draws[(d, "lofo", facility, metric)]
            value = loss["supervised"] - loss["supervised_plus"]
            low, high = interval(sample["supervised"] - sample["supervised_plus"])
            effects.append(("4 loss reduction", metric, facility, value, low, high))
    effects = pd.DataFrame(effects, columns=["comparison", "metric", "facility", "value", "low", "high"])
    effects = effects.sort_values(["comparison", "metric"], kind="stable")
    effects.round(4).to_csv(OUT / "foundation_effects.csv", index=False)
    effects["above"], effects["below"] = effects["low"] > 0, effects["high"] < 0
    print(effects.query("metric == 'f1'").round(3).to_string(index=False), "\n")
    counts = effects.groupby(["comparison", "metric"])
    print(counts.agg({"value": "mean", "above": "sum", "below": "sum"}).round(3).to_string(), "\n")
    faults = matched.groupby(["detector", "trained_on", "fault"])["f1"].mean().unstack()
    print(faults.round(3).to_string())


if __name__ == "__main__":
    main()
