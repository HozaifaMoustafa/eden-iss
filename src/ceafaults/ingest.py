"""Turn each source into one schema: facility, unit, time, temp, rh on a 5-minute grid.

Cleaning is deliberately light. See `docs/project-plan.md`, protocol step 4.
"""

import io
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from .config import CHANNELS, FREQ, LIMITS, PER_HOUR


def _bin(series: pd.Series) -> pd.Series:
    return series.sort_index().resample(FREQ).median()


def mask_error_codes(frame: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Blank values on or beyond the possible range. A saturated 100 % RH reading is real and is kept."""
    frame, counts = frame.copy(), {}
    for channel in CHANNELS:
        low, high = LIMITS[channel]
        bad = frame[channel] <= low
        bad |= (frame[channel] > high) if channel == "rh" else (frame[channel] >= high)
        counts[channel] = int(bad.sum())
        frame.loc[bad, channel] = np.nan
    return frame, counts


def fill_unchanged(series: pd.Series, alive: pd.Series, tolerance: float) -> tuple[pd.Series, pd.Series]:
    """Fill gaps left by a logger that writes a value only when it changes.

    A gap is filled with the previous value only if the logger kept writing other channels during at
    least 90 % of it and the next reading is within `tolerance` of the previous one. Returns the filled
    series and a mask of the filled slots.
    """
    values = series.to_numpy(float).copy()
    alive = alive.to_numpy(bool)
    filled = np.zeros(len(values), bool)
    known = np.flatnonzero(np.isfinite(values))
    for left, right in zip(known[:-1], known[1:]):
        if right - left > 1 and abs(values[right] - values[left]) <= tolerance:
            if alive[left + 1 : right].mean() >= 0.9:
                values[left + 1 : right] = values[left]
                filled[left + 1 : right] = True
    return pd.Series(values, series.index), pd.Series(filled, series.index)


def frozen_mask(frame: pd.DataFrame, minimum: int = PER_HOUR) -> np.ndarray:
    """True where every column keeps exactly the same value for at least `minimum` steps."""
    same = (frame.diff() == 0).all(axis=1).to_numpy()
    edges = np.diff(np.r_[0, same.astype(int), 0])
    mask = np.zeros(len(same), bool)
    for start, stop in zip(np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)):
        if stop - start >= minimum:
            mask[start:stop] = True
    return mask


def load_eden(raw_dir: Path) -> tuple[dict, list]:
    archive = zipfile.ZipFile(raw_dir / "eden.zip")
    names = [n for n in archive.namelist() if n.endswith(".csv") and n.count("/") == 2 and "MACOSX" not in n]
    columns = {}
    for name in names:
        table = pd.read_csv(archive.open(name))
        key = "/".join(name.split("/")[1:])[:-4]
        columns[key] = pd.Series(table.iloc[:, 1].to_numpy(), pd.to_datetime(table.iloc[:, 0]))
    everything = pd.DataFrame(columns)
    frozen = frozen_mask(everything)
    pairs = {
        "feg1": ("ams-feg/temp-1", "ams-feg/rh-1"),
        "feg2": ("ams-feg/temp-2", "ams-feg/rh-2"),
        "ses1": ("ams-ses/temp-1", "ams-ses/rh-1"),
    }
    units, notes = {}, []
    for unit, (temp, rh) in pairs.items():
        frame = pd.DataFrame({"temp": everything[temp], "rh": everything[rh]})
        frame[frozen] = np.nan
        units[unit] = pd.DataFrame({c: _bin(frame[c]) for c in CHANNELS})
        notes.append({"unit": unit, "logger_freeze_hours": round(frozen.sum() / PER_HOUR, 1)})
    return units, notes


def load_agc4(raw_dir: Path) -> tuple[dict, list]:
    archive = zipfile.ZipFile(raw_dir / "agc4.zip")
    units, notes = {}, []
    for team in ["agrifusion", "ideas", "mugrow", "reference", "tomatonuts", "trigger"]:
        name = next(n for n in archive.namelist() if n.endswith(f"/{team}.csv") and "MACOSX" not in n)
        table = pd.read_csv(
            archive.open(name),
            usecols=["time", "compartment/air_temperature", "compartment/relative_humidity"],
        )
        index = pd.to_datetime(table["time"], utc=True).dt.tz_localize(None)
        frame = pd.DataFrame(
            {
                "temp": table["compartment/air_temperature"].to_numpy(),
                "rh": table["compartment/relative_humidity"].to_numpy(),
            },
            index,
        )
        units[team] = pd.DataFrame({c: _bin(frame[c]) for c in CHANNELS})
        notes.append({"unit": team})
    return units, notes


def load_spain(raw_dir: Path, site: str) -> tuple[dict, list]:
    archive = zipfile.ZipFile(raw_dir / "spain.zip")
    files = {
        "alava": {"comp0": "Alava_raw.csv"},
        "navarra": {f"comp{i}": f"Navarra_comp{i}_raw.csv" for i in range(2)},
        "cartagena": {f"comp{i}": f"Cartagena_comp{i}_raw.csv" for i in range(3)},
    }[site]
    units, notes = {}, []
    for unit, suffix in files.items():
        name = next(n for n in archive.namelist() if n.endswith("/" + suffix))
        table = pd.read_csv(io.BufferedReader(archive.open(name)), low_memory=False)
        index = pd.to_datetime(table.pop("dateTime"))
        table.index = index
        table = table.sort_index()
        temp = next(c for c in table if c.startswith("DB_TEMP_INT"))
        rh = next(c for c in table if c.startswith("REL_HUM_INT"))
        alive = table.notna().any(axis=1).resample(FREQ).max().fillna(False).astype(bool)
        frame = pd.DataFrame({"temp": _bin(table[temp]), "rh": _bin(table[rh])})
        frame, _ = mask_error_codes(frame)
        note = {"unit": unit}
        for channel, tolerance in (("temp", 0.3), ("rh", 2.0)):
            note[f"{channel}_coverage_logged"] = round(frame[channel].notna().mean(), 3)
            frame[channel], filled = fill_unchanged(frame[channel], alive, tolerance)
            note[f"{channel}_coverage_filled"] = round(frame[channel].notna().mean(), 3)
            if channel == "rh":
                saturated = (frame[channel][filled] >= 99).mean() if filled.any() else np.nan
                note["rh_filled_share_saturated"] = round(float(saturated), 3)
        units[unit] = frame
        notes.append(note)
    return units, notes


def load(facility: str, raw_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return the tidy table for one facility and a table of quality notes."""
    if facility == "eden":
        units, notes = load_eden(raw_dir)
    elif facility == "agc4":
        units, notes = load_agc4(raw_dir)
    else:
        units, notes = load_spain(raw_dir, facility)
    parts = []
    for (unit, frame), note in zip(units.items(), notes):
        frame, codes = mask_error_codes(frame)
        note.update({f"{c}_error_codes_5min": n for c, n in codes.items()})
        note.update(
            facility=facility,
            start=frame.index.min(),
            end=frame.index.max(),
            temp_coverage=round(frame["temp"].notna().mean(), 3),
            rh_coverage=round(frame["rh"].notna().mean(), 3),
        )
        frame.index.name = "time"
        parts.append(frame.reset_index().assign(facility=facility, unit=unit))
    tidy = pd.concat(parts, ignore_index=True)[["facility", "unit", "time", *CHANNELS]]
    return tidy, pd.DataFrame(notes)
