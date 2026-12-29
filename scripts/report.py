"""Aggregate the runs, compute confidence intervals, and apply the go/no-go gates of the project plan."""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from ceafaults.config import FACILITIES, FAULTS, NOMINAL_FPR, SEED, SEVERITIES

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data"
OUT = ROOT / "results"
SETTINGS = ["within", "lofo", "lofo_recal"]
TRAINED = ["isolation_forest", "cross_sensor", "supervised", "lstm_autoencoder"]
ORDER = ["rules", "day_difference", "local_ridge", *TRAINED]
# Shape and fill repeat what colour says, for colour-blind readers and black and white print.
MARKERS = {"within": ("o", True), "lofo": ("D", True), "lofo_recal": ("s", False)}
LABELS = {
    "within": "within: trained on this facility",
    "lofo": "lofo: trained on the other four",
    "lofo_recal": "lofo_recal: lofo, threshold reset here",
}
COLORS = {"within": "#0a6b3d", "lofo": "#dc7029", "lofo_recal": "#5b7fd6"}
CELL = ["channel", "fault", "severity"]


def read(kind: str) -> pd.DataFrame:
    frames = [pd.read_parquet(p) for p in sorted((DATA / "runs").glob(f"{kind}-*.parquet"))]
    return pd.concat([f for f in frames if len(f)], ignore_index=True)


def macro(frame: pd.DataFrame, metric: str) -> float:
    """Every channel, fault and severity counts equally."""
    return frame.groupby(CELL)[metric].mean().mean()


def bootstrap_macro(frame: pd.DataFrame, metric: str, clusters: pd.Series, draws: int = 1000) -> np.ndarray:
    """Macro average under resampling of clusters. `frame` must come from one facility."""
    cell = frame.groupby(CELL).ngroup().to_numpy()
    group, names = pd.factorize(clusters)
    total, count = (np.zeros((len(names), cell.max() + 1)) for _ in range(2))
    np.add.at(total, (group, cell), frame[metric].to_numpy(float))
    np.add.at(count, (group, cell), 1)
    # The same seed gives the same draws to every detector and setting, so differences are paired.
    picks = np.random.default_rng(SEED).integers(0, len(names), (draws, len(names)))
    with np.errstate(invalid="ignore"):
        return np.nanmean(total[picks].sum(1) / count[picks].sum(1), axis=1)


def interval(values: np.ndarray) -> tuple:
    return tuple(np.quantile(values, [0.025, 0.975]))


def main() -> None:
    scenarios, alarms = read("scenarios"), read("alarms")
    starts = {f: pd.read_pickle(DATA / "windows" / f"{f}.pkl")["test"].start for f in FACILITIES}
    scenarios["period"] = [str(starts[f][w])[:10] for f, w in zip(scenarios["facility"], scenarios["window"])]
    main_runs = scenarios[scenarios["detector"].isin(ORDER)]

    rows, draws = [], {}
    for (detector, setting, facility), part in main_runs.groupby(["detector", "setting", "facility"]):
        row = {"detector": detector, "setting": setting, "facility": facility}
        for metric in ("f1", "auc", "event", "event_by_chance", "precision", "recall"):
            row[metric] = macro(part, metric)
        sample = bootstrap_macro(part, "f1", part["window"])
        draws[detector, setting, facility] = sample
        row["f1_low"], row["f1_high"] = interval(sample)
        # Compartments of one site recorded in the same days are not independent: a wider interval.
        row["f1_low_period"], row["f1_high_period"] = interval(bootstrap_macro(part, "f1", part["period"]))
        clean = alarms.query("detector == @detector and setting == @setting and facility == @facility")
        row["fpr"] = clean["fpr"].mean()
        rows.append(row)
    summary = pd.DataFrame(rows)
    summary.round(4).to_csv(OUT / "summary_by_facility.csv", index=False)

    overall = summary.groupby(["detector", "setting"])[
        ["f1", "auc", "event", "event_by_chance", "precision", "recall", "fpr"]
    ].mean()
    overall["worst_fpr"] = summary.groupby(["detector", "setting"])["fpr"].max()
    overall = overall.reindex(pd.MultiIndex.from_product([ORDER, SETTINGS]))
    overall.round(3).to_csv(OUT / "summary.csv")
    print(overall.round(3).to_string(), "\n")

    by_fault = main_runs.groupby(["detector", "setting", "fault", "facility", "channel", "severity"])[
        ["f1", "auc"]
    ]
    by_fault = by_fault.mean().groupby(["detector", "setting", "fault"]).mean().unstack("fault")
    by_fault.round(3).to_csv(OUT / "summary_by_fault.csv")
    print(by_fault["f1"][FAULTS].reindex(ORDER, level=0).round(2).to_string(), "\n")
    print(by_fault["auc"][FAULTS].reindex(ORDER, level=0).round(2).to_string(), "\n")
    severity = main_runs.query("setting == 'lofo'").groupby(["detector", "severity"])["f1"].mean().unstack()
    print(severity[SEVERITIES].reindex(ORDER).round(2).to_string(), "\n")

    gaps = []
    for detector in TRAINED:
        for facility in FACILITIES:
            for other in ("lofo", "lofo_recal"):
                sample = draws[detector, "within", facility] - draws[detector, other, facility]
                low, high = interval(sample)
                point = summary.set_index(["detector", "setting", "facility"])["f1"]
                value = point[detector, "within", facility] - point[detector, other, facility]
                gaps.append((detector, facility, other, value, low, high))
    gaps = pd.DataFrame(gaps, columns=["detector", "facility", "compared_with", "f1_gap", "low", "high"])
    gaps.round(4).to_csv(OUT / "transfer_gap.csv", index=False)
    print(gaps.round(3).to_string(), "\n")

    matched = summary[summary["setting"].isin(["within_matched", "lofo_matched"])]
    matched = matched.pivot_table(index="detector", columns="setting", values=["f1", "auc", "fpr"])
    matched.reindex(ORDER).dropna().round(3).to_csv(OUT / "matched_fpr.csv")
    print(matched.round(3).to_string(), "\n")
    for setting, metric in (("lofo", "fpr"), ("lofo", "f1"), ("within", "auc"), ("lofo", "auc")):
        table = summary[summary["setting"] == setting].pivot(
            index="detector", columns="facility", values=metric
        )
        print(f"{setting} {metric}", table.reindex(ORDER)[FACILITIES].round(3).to_string(), "", sep="\n")

    unseen = scenarios[scenarios["detector"].isin(["supervised", "supervised_unseen_fault"])]
    unseen = unseen.groupby(["detector", "setting", "fault"])[["f1", "auc"]].mean().unstack("fault")
    unseen.round(3).to_csv(OUT / "unseen_fault.csv")
    print(unseen.round(2).to_string(), "\n")

    # Gates.
    sizes = {f: len(s) for f, s in starts.items()}
    lofo = summary[summary["setting"] == "lofo"]
    best = lofo.groupby("detector")["f1"].mean()
    excluded = gaps[gaps["compared_with"] == "lofo"].assign(out=lambda g: (g["low"] > 0) | (g["high"] < 0))
    excluded = excluded.groupby("detector")["out"].sum()
    ratio = lofo[lofo["detector"].isin(TRAINED)].assign(
        off=lambda g: (g["fpr"] >= 2 * NOMINAL_FPR) | (g["fpr"] <= NOMINAL_FPR / 2)
    )
    off = ratio.groupby("detector")["off"].sum()
    half = (lofo["f1_high"] - lofo["f1_low"]).max() / 2
    half_period = (lofo["f1_high_period"] - lofo["f1_low_period"]).max() / 2
    gates = [
        ("G1 data", min(sizes.values()) >= 30, f"test windows: {sizes}"),
        ("G2 headroom", best.max() <= 0.80, f"best lofo macro-F1: {best.idxmax()} {best.max():.3f}"),
        (
            "G3 signal",
            excluded.max() >= 3 or (off >= 3).sum() >= len(TRAINED) / 2,
            f"facilities with a gap whose interval excludes 0: {excluded.to_dict()}; "
            f"facilities with FPR off by 2x or more: {off.to_dict()}",
        ),
        (
            "G4 precision",
            half <= 0.05,
            f"largest half-width {half:.3f} (resampling windows), {half_period:.3f} (resampling periods)",
        ),
        ("G5 novelty", "manual", "needs the paywalled papers and a Scopus or Scholar search"),
    ]
    gates = pd.DataFrame(gates, columns=["gate", "passed", "evidence"])
    gates.to_csv(OUT / "gates.csv", index=False)
    print(gates.to_string())
    figures(summary)


def figures(summary: pd.DataFrame) -> None:
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    labels = [d.replace("_", " ") for d in ORDER]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), sharey=True)
    for axis, metric, title in (
        (axes[0], "f1", "Macro-F1 (marks: facilities, black bar: mean)"),
        (axes[1], "fpr", "False alarm rate on clean data (log scale)"),
    ):
        for i, name in enumerate(ORDER):
            for k, setting in enumerate(SETTINGS):
                values = summary[(summary["detector"] == name) & (summary["setting"] == setting)][metric]
                y = i + (k - 1) * 0.25
                shape, filled = MARKERS[setting]
                style = {"ls": "", "marker": shape, "ms": 5.5, "mec": COLORS[setting], "mew": 1.2}
                fill = COLORS[setting] if filled else "white"
                label = LABELS[setting] if i == 0 else None
                axis.plot(values, [y] * len(values), mfc=fill, alpha=0.75, label=label, **style)
                axis.plot([values.mean()] * 2, [y - 0.12, y + 0.12], color="#222", lw=2.5, zorder=4)
        axis.set_title(title, loc="left", fontsize=10)
        axis.grid(axis="x", color="#e5e5e5", lw=0.7)
        axis.set_axisbelow(True)
    axes[0].set_yticks(range(len(ORDER)), labels)
    axes[0].invert_yaxis()
    axes[1].set_xscale("log")
    axes[1].set_xticks([0.001, 0.01, 0.1], ["0.1%", "1%", "10%"])
    axes[1].axvline(NOMINAL_FPR, color="#444", lw=1, ls="--")
    axes[1].text(NOMINAL_FPR * 1.08, -0.62, "1% target", fontsize=8, color="#444")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=3, frameon=False)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.savefig(OUT / "transfer.png", dpi=170)


if __name__ == "__main__":
    main()
