"""Summarize the adaptation experiment. The design is in docs/week-5-adaptation.md."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from report import CELL, bootstrap_macro, interval, macro

from ceafaults.config import FACILITIES

ROOT = Path(__file__).resolve().parents[1]
RUNS, OUT = ROOT / "data/adaptation", ROOT / "results"
DAYS = [4, 8, 16, 32]
KEYS = ["method", "days", "facility"]
NAMES = {"eden": "EDEN ISS", "agc4": "Bleiswijk", "alava": "Álava", "navarra": "Navarra"}


def read(kind: str) -> pd.DataFrame:
    frame = pd.concat([pd.read_parquet(p) for p in sorted(RUNS.glob(f"{kind}-*.parquet"))])
    frame["matched"] = frame["setting"].str.endswith("_matched")
    name = frame["setting"].str.removesuffix("_matched")
    reset = name.str.extract(r"^source_reset_(\d+)$")[0]
    frame["method"] = name.where(reset.isna(), "source_reset")
    frame["days"] = 4 * reset.astype(float).fillna(frame["length"]).astype(int)
    # No usable threshold was defined for these, so only their matched result counts.
    undefined = frame["method"].isin(["pooled", "own_only"]) | (
        (frame["method"] == "weighted") & (frame["days"] == 4)
    )
    return frame[frame["matched"] | ~undefined].reset_index(drop=True)


def main() -> None:
    rows, alarms = read("scenarios"), read("alarms")
    print("repeats per cell:", rows.groupby(KEYS)["repeat"].nunique().unique())
    print(rows.groupby("facility")["block_start"].unique().to_string(), "\n")
    matched = rows[rows["matched"]]
    scores = matched.groupby([*KEYS, "window", *CELL])[["f1", "auc"]].mean().reset_index()
    draws = {
        (*key, m): bootstrap_macro(part, m, part["window"])
        for key, part in scores.groupby(KEYS)
        for m in ("f1", "auc")
    }
    table = pd.DataFrame(
        [(*key, macro(part, "f1"), macro(part, "auc")) for key, part in scores.groupby(KEYS)],
        columns=[*KEYS, "f1_matched", "auc"],
    )
    usable = rows[~rows["matched"]].groupby([*KEYS, *CELL])["f1"].mean().groupby(KEYS).mean().rename("f1")
    false = alarms[~alarms["matched"]].groupby(KEYS)["fpr"].mean()
    table = table.merge(pd.concat([usable, false], axis=1).reset_index(), on=KEYS, how="outer")
    table.round(4).to_csv(OUT / "adaptation.csv", index=False)
    print(table.groupby(["method", "days"]).mean(numeric_only=True).round(3).to_string(), "\n")
    print(table.pivot_table(index=["method", "days"], columns="facility", values="f1_matched").round(3), "\n")
    print(table.pivot_table(index=["method", "days"], columns="facility", values="fpr").round(3), "\n")

    # Check against the training size experiment, which trained the same 144-window models.
    size = pd.read_csv(OUT / "training_size.csv").query("detector == 'supervised'")
    earlier = size.query("setting == 'lofo' and size == 144").set_index("facility")["f1_matched"]
    source = table.query("method == 'source'").set_index("facility")["f1_matched"]
    print("largest difference from the week 5 source result:", (earlier - source).abs().max().round(4), "\n")

    point = scores.groupby(KEYS).apply(lambda p: pd.Series({m: macro(p, m) for m in ("f1", "auc")}))
    effects = []
    for days in DAYS:
        for method, other, key in (
            ("weighted", "source", 0),
            ("weighted", "own_only", days),
            ("weighted", "pooled", days),
            ("pooled", "source", 0),  # added after seeing the results
        ):
            for metric in ("f1", "auc"):
                for facility in FACILITIES:
                    left, right = (method, days, facility), (other, key, facility)
                    low, high = interval(draws[(*left, metric)] - draws[(*right, metric)])
                    value = point.loc[left, metric] - point.loc[right, metric]
                    effects.append((f"{method} - {other}", days, metric, facility, value, low, high))
    columns = ["comparison", "days", "metric", "facility", "value", "low", "high"]
    effects = pd.DataFrame(effects, columns=columns)
    effects.round(4).to_csv(OUT / "adaptation_effects.csv", index=False)
    effects["above"], effects["below"] = effects["low"] > 0, effects["high"] < 0
    print(effects.query("metric == 'f1'").round(3).to_string(), "\n")
    counts = effects.groupby(["comparison", "metric", "days"], sort=False)
    print(counts.agg({"value": "mean", "above": "sum", "below": "sum"}).round(3).to_string(), "\n")

    each = matched.groupby([*KEYS, "repeat", *CELL])["f1"].mean().groupby([*KEYS, "repeat"]).mean()
    spread = each.groupby(level=KEYS).agg(["min", "max"]).reset_index()
    spread.round(4).to_csv(OUT / "adaptation_by_start.csv", index=False)
    print(spread.query("method == 'weighted'").round(3).to_string())
    figure(table, size.query("setting == 'within' and size == 36").set_index("facility")["f1_matched"])


def figure(table: pd.DataFrame, ceiling: pd.Series) -> None:
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    styles = {
        "pooled": ("#0a6b3d", "o", "added, equal weight"),
        "weighted": ("#dc7029", "D", "added, half of the weight"),
        "own_only": ("#5b7fd6", "s", "new days alone"),
    }
    average = table.groupby(["method", "days"])["f1_matched"].mean().reset_index()
    panels = [("Mean of five", average, ceiling.mean())]
    for f in FACILITIES:
        panels.append((NAMES.get(f, "Cartagena"), table[table["facility"] == f], ceiling[f]))
    fig, axes = plt.subplots(1, 6, figsize=(12, 3.5), sharey=True)
    for axis, (title, part, top) in zip(axes, panels, strict=True):
        axis.axhline(top, color="#555555", lw=1.5, ls="--", label="36 own windows over the whole past")
        start = part.query("method == 'source'")["f1_matched"].iloc[0]
        for method, (color, marker, label) in styles.items():
            line = part[part["method"] == method].sort_values("days")
            x, y = np.arange(1, 5), line["f1_matched"].to_numpy()
            if method != "own_only":
                x, y = np.arange(5), np.concatenate([[start], y])
            axis.plot(x, y, color=color, marker=marker, lw=2, ms=6, label=label)
        axis.set_xticks(range(5), ["0", *map(str, DAYS)])
        axis.set_title(title, loc="left", fontsize=10)
        axis.grid(axis="y", color="#e5e5e5", lw=0.7)
    axes[0].set_ylim(0)
    axes[0].set_ylabel("Macro-F1 at 1% false alarms")
    fig.supxlabel("Recorded days from the new greenhouse", fontsize=10, y=0.1)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=4, frameon=False)
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    fig.savefig(OUT / "adaptation.png", dpi=170)


if __name__ == "__main__":
    main()
