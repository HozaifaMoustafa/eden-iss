"""Forecast every test, training and calibration window with Chronos-2. Finished parts are skipped.

Usage: python scripts/forecast.py MODEL_FOLDER
"""

import hashlib
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import torch
from chronos import Chronos2Pipeline

from ceafaults.config import CHANNELS, FACILITIES, PARTNER, RESOLUTION, SEED, WINDOW
from ceafaults.faults import make_scenarios
from ceafaults.forecasts import QUANTILES, STEP, forecast_all

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/forecasts"
SHA256 = "ddcda3c7508bf2528087723e98a20707cc04b7f370ae275a9fd88078ddba4f42"


def scenarios_for(windows, facility: str, part: str, channel: str) -> dict:
    if part == "test":
        return make_scenarios(windows, channel, SEED)
    if part == "fit":
        return make_scenarios(windows, channel, SEED + 1 + FACILITIES.index(facility), severities=None)
    return {"x": np.empty((0, WINDOW)), "label": np.empty((0, WINDOW), bool), "window": np.empty(0, int)}


def main(folder: Path) -> None:
    digest = hashlib.file_digest(open(folder / "model.safetensors", "rb"), "sha256").hexdigest()
    if digest != SHA256:
        sys.exit("The model weights are not the version used in this experiment.")
    pipeline = Chronos2Pipeline.from_pretrained(
        str(folder), device_map="cuda" if torch.cuda.is_available() else "cpu"
    )

    def predict(history):
        with torch.inference_mode():
            blocks, _ = pipeline.predict_quantiles(
                history.astype("float32"), prediction_length=STEP, quantile_levels=QUANTILES, batch_size=256
            )
        return np.stack([b[0].cpu().numpy() for b in blocks])

    OUT.mkdir(parents=True, exist_ok=True)
    for part in ("calibration", "test", "fit"):
        for facility in FACILITIES:
            windows = pickle.loads((ROOT / f"data/windows/{facility}.pkl").read_bytes())[part]
            for channel in CHANNELS:
                path = OUT / f"{facility}-{part}-{channel}.npz"
                if path.exists():
                    continue
                begin = time.time()
                s = scenarios_for(windows, facility, part, channel)
                clean, faulty = forecast_all(
                    predict,
                    s["x"],
                    windows.values[PARTNER[channel]],
                    windows.values[channel],
                    s["window"],
                    s["label"],
                )
                temporary = path.with_suffix(".tmp.npz")
                np.savez(temporary, clean=clean.astype("float32"), faulty=faulty.astype("float32"))
                temporary.rename(path)
                width = (clean[..., 2] - clean[..., 0]).min() / RESOLUTION[channel]
                print(
                    path.stem,
                    len(s["x"]),
                    f"{time.time() - begin:.0f}s",
                    f"min width {width:.2f}",
                    flush=True,
                )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
