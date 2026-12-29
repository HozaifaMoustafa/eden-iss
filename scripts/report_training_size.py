"""Summarize the week 5 experiment. The design is in docs/week-5-training-size.md."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from report import CELL, COLORS, MARKERS, bootstrap_macro, interval, macro

from ceafaults.config import FACILITIES

ROOT = Path(__file__).resolve().parents[1]
RUNS, OUT = ROOT / "data/training_size", ROOT / "results"
DETECTORS = ["supervised", "isolation_forest", "cross_sensor"]
EFFECTS = {
    "facility effect": (("within", 36), ("lofo", 36)),
    "size effect": (("lofo", 144), ("lofo", 36)),
    "week 3 comparison": (("within", 36), ("lofo", 144)),
}


def read(kind: str) -> pd.DataFrame:
    return pd.concat([pd.read_parquet(p) for p in sorted(RUNS.glob(f"{kind}-*.parquet"))], ignore_index=True)


def main() -> None:
    rows = read("scenarios")
    rows["matched"] = rows["setting"].str.endswith("_matched")
    rows["setting"] = rows["setting"].str.removesuffix("_matched")
    keys = ["detector", "setting", "size", "facility"]
    print("repeats per cell:", sorted(rows.groupby(keys)["repeat"].nunique().unique()))
    # Average the repeats first: they share the same test windows, so they are not extra test data.
    scores = rows[rows["matched"]].groupby([*keys, "window", *CELL])[["f1", "auc"]].mean().reset_index()
    plain = rows[~rows["matched"]].groupby([*keys, *CELL])["f1"].mean().groupby(keys).mean()
    alarms = read("alarms")
    alarms = alarms[~alarms["setting"].str.endswith("_matched")].groupby(keys)["fpr"].mean()

    summary, draws = [], {}
    for key, part in scores.groupby(keys):
        for metric in ("f1", "auc"):
            draws[(*key, metric)] = bootstrap_macro(part, metric, part["window"])
        summary.append((*key, macro(part, "f1"), macro(part, "auc"), plain[key], alarms[key]))
    summary = pd.DataFrame(summary, columns=[*keys, "f1_matched", "auc", "f1", "fpr"])
    summary.round(4).to_csv(OUT / "training_size.csv", index=False)
    mean = summary.groupby(["detector", "setting", "size"])[["f1_matched", "auc", "f1", "fpr"]].mean()
    print(mean.round(3).to_string(), "\n")
    each = rows[rows["matched"]].groupby([*keys, "repeat", *CELL])["f1"].mean()
    each = each.groupby(["detector", "setting", "size", "repeat"]).mean()
    print(
        "spread over repeats\n", each.groupby(level=[0, 1, 2]).agg(["min", "max"]).round(3).to_string(), "\n"
    )

    effects = []
    point = summary.set_index(keys).rename(columns={"f1_matched": "f1m"})
    for detector in DETECTORS:
        for effect, (a, b) in EFFECTS.items():
            for metric, column in (("f1", "f1m"), ("auc", "auc")):
                for facility in FACILITIES:
                    left, right = (detector, *a, facility), (detector, *b, facility)
                    low, high = interval(draws[(*left, metric)] - draws[(*right, metric)])
                    value = point.loc[left, column] - point.loc[right, column]
                    effects.append((detector, effect, metric, facility, value, low, high))
    effects = pd.DataFrame(
        effects, columns=["detector", "effect", "metric", "facility", "value", "low", "high"]
    )
    effects.round(4).to_csv(OUT / "training_size_effects.csv", index=False)
    effects["above"], effects["below"] = effects["low"] > 0, effects["high"] < 0
    print(effects[effects["detector"] == "supervised"].round(3).to_string(), "\n")
    counts = effects.groupby(["detector", "effect", "metric"], sort=False)
    print(counts.agg({"value": "mean", "above": "sum", "below": "sum"}).round(3).to_string())
    figure(summary[summary["detector"] == "supervised"])


def figure(table: pd.DataFrame) -> None:
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    names = {"eden": "EDEN ISS", "agc4": "Bleiswijk", "alava": "Álava", "navarra": "Navarra"}
    fig, axes = plt.subplots(1, 6, figsize=(12, 3.4), sharey=True)
    average = table.groupby(["setting", "size"])["f1_matched"].mean().reset_index()
    panels = [("Mean of five", average)]
    panels += [(names.get(f, "Cartagena"), table[table["facility"] == f]) for f in FACILITIES]
    labels = {"within": "trained on this facility", "lofo": "trained on the other four"}
    for axis, (title, part) in zip(axes, panels, strict=True):
        for setting, label in labels.items():
            line = part[part["setting"] == setting].sort_values("size")
            style = {"color": COLORS[setting], "marker": MARKERS[setting][0], "lw": 2, "ms": 6}
            axis.plot(line["size"], line["f1_matched"], label=label, **style)
        axis.set_xscale("log")
        axis.set_xticks([12, 36, 144], ["12", "36", "144"])
        axis.minorticks_off()
        axis.set_title(title, loc="left", fontsize=10)
        axis.grid(axis="y", color="#e5e5e5", lw=0.7)
    axes[0].set_ylim(0)
    axes[0].set_ylabel("Macro-F1 at 1% false alarms")
    fig.supxlabel("Training windows (4 days each, log scale)", fontsize=10, y=0.1)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=2, frameon=False)
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    fig.savefig(OUT / "training_size.png", dpi=170)


if __name__ == "__main__":
    main()
