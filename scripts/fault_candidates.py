"""Choose and plot periods that may hold a real sensor fault. Rules: docs/real-faults.md.

The key (which case was chosen for which reason) goes to data/, which is not published.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from ceafaults.config import CHANNELS, FACILITIES, PARTNER, PER_DAY, PER_HOUR, SEED

OUT = Path("data/real_faults")
MOVES = {"temp": 1.0, "rh": 5.0}
JUMP = {"temp": 4.0, "rh": 15.0}
LEAVE = {"temp": 2.0, "rh": 10.0}
NAMES = {"temp": "Temperature (°C)", "rh": "Humidity (% RH)"}
INK, OTHER, MAIN = "#26332c", "#b9c2bc", "#0a6b3d"


def runs(mask):
    edges = np.diff(np.r_[0, mask.astype(int), 0])
    return zip(np.flatnonzero(edges == 1), np.flatnonzero(edges == -1))


def frozen(frame, channel):
    x, partner = frame[channel], frame[PARTNER[channel]]
    for start, stop in runs((x.diff() == 0).to_numpy()):
        start -= 1
        if stop - start < 6 * PER_HOUR or (channel == "rh" and x.iloc[start] >= 99):
            continue
        part = partner.iloc[start:stop]
        if part.max() - part.min() >= MOVES[PARTNER[channel]]:
            yield (stop - start) / PER_HOUR, (start + stop) // 2


def jump(frame, channel):
    x = frame[channel]
    away = (x - x.rolling(2 * PER_HOUR + 1, center=True, min_periods=PER_HOUR).median()).abs()
    for start, stop in runs((away >= JUMP[channel]).to_numpy()):
        if stop - start <= PER_HOUR // 2:
            yield away.iloc[start:stop].max() / JUMP[channel], (start + stop) // 2


def leaving(wide, unit):
    others = wide.drop(columns=unit)
    if others.empty:
        return
    gap = (
        (wide[unit] - others.median(axis=1)).rolling(PER_DAY, center=True, min_periods=PER_DAY // 2).median()
    )
    usual = gap.resample("1D").median().rolling(31, center=True, min_periods=15).median()
    yield from ((gap - usual.reindex(gap.index, method="ffill")).abs()).items()


def search(facility, tidy):
    frames = {u: g.set_index("time")[CHANNELS].asfreq("5min") for u, g in tidy.groupby("unit")}
    found = []
    for channel in CHANNELS:
        wide = pd.DataFrame({u: f[channel] for u, f in frames.items()})
        for unit, frame in frames.items():
            for name, method in (("frozen", frozen), ("jump", jump)):
                found += [(name, s, unit, channel, frame.index[i]) for s, i in method(frame, channel)]
            away = pd.Series(dict(leaving(wide, unit)), dtype=float)
            if len(away) and away.max() >= LEAVE[channel]:
                found.append(("leaving", away.max() / LEAVE[channel], unit, channel, away.idxmax()))
    table = pd.DataFrame(found, columns=["reason", "strength", "unit", "channel", "time"])
    return frames, table.assign(facility=facility).sort_values("strength", ascending=False)


def plot(case, frames, path):
    start, stop = case.time - pd.Timedelta("2D"), case.time + pd.Timedelta("2D")
    figure, axes = plt.subplots(2, 1, figsize=(6, 6.6), sharex=True)
    for axis, channel in zip(axes, CHANNELS):
        others = [u for u in frames if u != case.unit]
        for k, unit in enumerate(others):
            line = frames[unit][channel][start:stop]
            axis.plot(line.index, line, color=OTHER, lw=1, label="other units, same place" if not k else None)
        line = frames[case.unit][channel][start:stop]
        axis.plot(line.index, line, color=MAIN, lw=2, label="this sensor")
        axis.set_title(NAMES[channel], loc="left", fontsize=12, color=INK)
        axis.grid(axis="y", color="#e6eae7", lw=0.8)
        axis.spines[["top", "right", "left"]].set_visible(False)
        axis.tick_params(colors=INK, labelsize=10, length=0)
    axes[1].xaxis.set_major_locator(matplotlib.dates.DayLocator())
    axes[1].xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%d %b"))
    axes[0].legend(frameon=False, fontsize=10, loc="lower right", bbox_to_anchor=(1, 1), ncols=2)
    figure.suptitle(f"Case {case.Index + 1}", x=0.02, ha="left", fontsize=16, weight="bold", color=INK)
    figure.tight_layout()
    figure.savefig(path, dpi=180, facecolor="white")
    plt.close(figure)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    sites, picked = {}, []
    for facility in FACILITIES:
        sites[facility], table = search(facility, pd.read_parquet(f"data/tidy/{facility}.parquet"))
        print(facility, table.groupby(["reason", "channel"]).size().to_dict())
        picked.append(table.drop_duplicates("reason"))
    picked = pd.concat(picked)
    ordinary = []
    while len(ordinary) < round(len(picked) / 3):
        facility = rng.choice(FACILITIES)
        unit = rng.choice(list(sites[facility]))
        frame = sites[facility][unit]
        i = int(rng.integers(2 * PER_DAY, len(frame) - 2 * PER_DAY))
        near = frame.iloc[i - 2 * PER_DAY : i + 2 * PER_DAY]
        if near.notna().all(axis=1).mean() > 0.97:
            ordinary.append(
                dict(
                    reason="ordinary",
                    strength=0.0,
                    unit=unit,
                    channel="",
                    time=frame.index[i],
                    facility=facility,
                )
            )
    cases = (
        pd.concat([picked, pd.DataFrame(ordinary)]).sample(frac=1, random_state=SEED).reset_index(drop=True)
    )
    cases.to_csv(OUT / "key.csv", index_label="row")
    for case in cases.itertuples():
        plot(case, sites[case.facility], OUT / f"case-{case.Index + 1:02d}.png")
    print(len(cases), "cases")


if __name__ == "__main__":
    main()
