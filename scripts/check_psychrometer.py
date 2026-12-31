"""Does the humidity logged in Cartagena follow from its dry- and wet-bulb temperatures?

Used in docs/fault-statistics.md. Prints a table; writes nothing.
"""

import io
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PRESSURE = 1013.25  # hPa, standard sea level; the real pressure is not in the dataset
PSYCHROMETER = 6.62e-4  # per K, for a ventilated psychrometer


def saturation(t):
    """Saturation vapour pressure over water in hPa (Magnus formula)."""
    return 6.112 * np.exp(17.62 * t / (243.12 + t))


def humidity(dry, wet):
    return 100 * (saturation(wet) - PSYCHROMETER * PRESSURE * (dry - wet)) / saturation(dry)


def compare(archive: zipfile.ZipFile, unit: int) -> dict:
    name = next(n for n in archive.namelist() if n.endswith(f"Cartagena_comp{unit}_raw.csv"))
    table = pd.read_csv(io.BufferedReader(archive.open(name)), low_memory=False)
    table.index = pd.to_datetime(table.pop("dateTime"))
    prefixes = {"rh": "REL_HUM_INT", "dry": "DB_TEMP_INT_0", "dry2": "DB_TEMP_INT_1", "wet": "WB_TEMP_0"}
    columns = {k: next(c for c in table if c.startswith(p)) for k, p in prefixes.items()}
    f = pd.DataFrame({k: table[c].sort_index().resample("5min").median() for k, c in columns.items()})
    valid = f["dry"].between(1, 50) & f["wet"].between(1, 50) & f["rh"].between(5, 98)
    gap = (humidity(f["dry"], f["wet"]) - f["rh"])[valid]
    both = f[["dry", "dry2"]].dropna()
    return {
        "unit": f"comp{unit}",
        "readings": len(gap),
        "median_gap": gap.median(),
        "median_abs_gap": gap.abs().median(),
        "within_2_rh": (gap.abs() <= 2).mean(),
        "two_dry_bulbs_identical": (both["dry"] == both["dry2"]).mean(),
    }


def main() -> None:
    with zipfile.ZipFile(ROOT / "data/raw/spain.zip") as archive:
        print(pd.DataFrame([compare(archive, u) for u in range(3)]).round(3).to_string(index=False), "\n")
    grid = np.linspace(0, 25, 25001)
    for rh in (70, 90):
        wet = np.interp(rh, humidity(25, grid), grid)
        dry_error, wet_error = humidity(26, wet) - rh, humidity(25, wet + 1) - rh
        print(f"25 °C and {rh} % RH: dry bulb +1 °C gives {dry_error:+.1f}, wet bulb +1 °C {wet_error:+.1f}")


if __name__ == "__main__":
    main()
