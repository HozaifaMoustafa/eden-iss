# Project plan: cross-facility benchmark for greenhouse sensor fault detection

Written 29 December 2026, **before any week 1–3 result was computed**. Changes made after seeing results are listed at the end.

## Question

If a sensor fault detector is built on some greenhouses, does it still work in a greenhouse it has never seen?

- **RQ1.** How much detection quality is lost when moving from "trained on this facility" to "trained on the other facilities"?
- **RQ2.** Does the false alarm rate chosen at the source survive the move, and does a short unlabeled sample from the target repair it?
- **RQ3.** Which kinds of detector transfer best: rules, untrained local models, one-class models, or supervised models?

## Data

| Facility | Units used | Period | Source |
|---|---|---|---|
| `eden` EDEN ISS, Antarctica | 3 sensor pairs (2 greenhouse, 1 service section) | 2020 | [Zenodo 11485183](https://zenodo.org/records/11485183) |
| `agc4` Bleiswijk, Netherlands | 6 compartments | Sep–Nov 2024 | [4TU](https://data.4tu.nl/datasets/fa102772-32db-4b30-bace-12f2016722ce) |
| `alava`, Spain | 1 compartment | 2023–2026 | [Zenodo 21037153](https://doi.org/10.5281/zenodo.21037153) |
| `navarra`, Spain | 2 compartments | 2021–2026 | same |
| `cartagena`, Spain | 3 compartments | 2024–2026 | same |

Air temperature and relative humidity are the only indoor channels that all five facilities measure, so the core benchmark uses those two. The three Spanish sites share one vendor and one logging system, so they are not fully independent of each other.

## Protocol

1. **Grid.** 5-minute UTC-ordered grid per unit.
2. **Windows.** Non-overlapping 4-day windows: 2 days of history, then 2 days that are scored.
3. **Split.** The first 60% of each facility's time span is for training and the last 40% for testing. Up to 60 training and 40 test windows per facility, spread evenly over time.
4. **Screening is minimal.** Only missing data, documented or evident error codes, impossible values, and whole-logger freezes are removed. The detectors' own rules are *not* used to choose windows, because that would favour the rules.
5. **Faults.** Bias, drift, stuck, quasi-stuck, spikes and noise, at three severities in **native units** (for bias: 1, 2, 4 °C and 5, 10, 20 % RH). Humidity is clipped to 0–100 %, as a real sensor would be. Dropouts are left out because a missing-value check finds them trivially.
6. **Derived channels are excluded.** Vapour pressure deficit, water deficit and absolute humidity are computed from the same probes. Leaving them clean while corrupting temperature would leak the answer.
7. **Features are causal.** They use only the present and the past.
8. **Detectors.** Rules; 24-hour difference; local ridge fitted on each window's own history; Isolation Forest; cross-sensor regression; supervised LightGBM on injected faults; LSTM autoencoder.
9. **Settings.** `within`: trained on the target facility's own past. `lofo`: leave-one-facility-out. `lofo_recal`: as `lofo`, with the threshold reset on unlabeled windows from the target's past.
10. **Threshold.** 99th percentile of scores on clean calibration windows that were not used for fitting (nominal false positive rate 1%).
11. **Metrics.** Pointwise F1 averaged over scenarios, AUC against clean test windows, event recall, and the false positive rate actually obtained. No point adjustment. Confidence intervals resample windows, because scenarios in one window are not independent.

## Go / no-go rule for week 4

Fixed in advance. Continue only if **all** hold:

| Gate | Condition |
|---|---|
| G1 Data | Every facility gives at least 30 test windows |
| G2 Headroom | No detector exceeds macro-F1 0.80 in the `lofo` setting, averaged over facilities |
| G3 Signal | For at least one trained detector, the `within` minus `lofo` macro-F1 gap has a 95% interval excluding zero in 3 or more facilities, **or** the `lofo` false positive rate is off its 1% target by a factor of 2 or more in 3 or more facilities for at least half of the trained detectors |
| G4 Precision | The 95% interval of macro-F1 has a half-width of at most 0.05 for every facility and detector in `lofo` |
| G5 Novelty | No paper is found that already tests agricultural sensor fault detection on an unseen facility. This needs a manual check of [Shekarian et al. 2024](https://doi.org/10.1016/j.compag.2024.109198), which is paywalled, and a Scopus or Google Scholar search |

If G2 or G3 fails, transfer is either solved or not a problem, and the project should change direction. If G4 fails, more windows are needed before any claim.

## Schedule

| Week | Work | Output |
|---|---|---|
| 1 | Ingest five facilities, one schema, data quality checks | Parquet files, quality report |
| 2 | Windows, fault injection, features, tests | Benchmark data |
| 3 | Seven detectors in three settings | Results table |
| 4 | **Decision**, using the gates above | Go or no-go |
| 5–6 | Foundation models and adaptation with a few target days; more channels where shared | Main experiment |
| 7–8 | Real fault candidates, ablations, IAC 2027 abstract (due 28 February 2027) | Final tables |
| 9–10 | Paper draft, frozen release on Zenodo | Preprint |
| 11–12 | Streamlit demo and write-up | Portfolio |

## Where it runs

Everything runs in the cloud. Weeks 1–3 need only a CPU. Kaggle is the main environment (free CPU, plus about 30 GPU hours a week for the later stages), Colab is the backup, and GitHub holds the code. See `notebooks/`.

## Scope

This repository is for this project only. Zero-shot forecasting and virtual sensors with uncertainty will be separate projects in separate repositories, reusing a tagged release of this package.

## Changes after seeing results

1. **Rounding fix (29 December 2026).** The first run showed drift being detected more easily than bias, which made no sense. The injected drift and noise broke the sensors' rounding: consecutive equal readings make up 4–42% of clean data but were almost absent inside injected drift. The supervised model could therefore recognize the injection itself. All values, clean and faulty, are now rounded to one grid (0.1 °C, 0.5 % RH) and everything was rerun. The gates did not change.
2. **Extra comparison at a matched false alarm rate.** F1 at different false alarm rates is not a fair comparison, so the results also give F1 with each threshold set to exactly 1% on the clean test windows. This cannot be used in practice and does not enter the gates.
3. **Wider intervals.** Compartments of one site recorded on the same days are not independent. Intervals that resample recording periods are reported next to the planned ones.
4. **Longer autoencoder training.** At 15 epochs the LSTM autoencoder was undertrained: reconstruction error 0.033 against 0.008 at 60 epochs on Navarra temperature. It now trains for 60 epochs.
