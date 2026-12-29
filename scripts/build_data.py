"""Week 1 and 2: download, clean, and cut the five facilities into windows."""

import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

from ceafaults.config import FACILITIES
from ceafaults.download import download_all
from ceafaults.ingest import load
from ceafaults.windows import cut

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data"


def build(facility: str):
    tidy, notes = load(facility, DATA / "raw")
    tidy.to_parquet(DATA / "tidy" / f"{facility}.parquet", index=False)
    windows = cut(tidy)
    with open(DATA / "windows" / f"{facility}.pkl", "wb") as handle:
        pickle.dump(windows, handle)
    sizes = {"facility": facility, **{k: len(v) for k, v in windows.items()}}
    for part in ("fit", "test"):
        for channel in ("temp", "rh"):
            sizes[f"{part}_{channel}_mean"] = round(windows[part].values[channel].mean(), 1)
            sizes[f"{part}_{channel}_daily_sd"] = round(
                windows[part].values[channel][:, 576:].std(1).mean(), 2
            )
    return notes, sizes


if __name__ == "__main__":
    for folder in ("tidy", "windows"):
        (DATA / folder).mkdir(parents=True, exist_ok=True)
    (ROOT / "results").mkdir(exist_ok=True)
    download_all(DATA / "raw")
    with ProcessPoolExecutor(4) as pool:
        notes, sizes = zip(*pool.map(build, FACILITIES))
    quality = pd.concat(notes, ignore_index=True)
    quality = quality[["facility", "unit", *[c for c in quality if c not in ("facility", "unit")]]]
    quality.to_csv(ROOT / "results" / "data_quality.csv", index=False)
    table = pd.DataFrame(sizes)
    table.to_csv(ROOT / "results" / "windows.csv", index=False)
    print(quality.T.to_string(), table.T.to_string(), sep="\n\n")
