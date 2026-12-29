# Week 5: training size or unseen facility?

Design written 29 December 2026, **before running it**.

## Why

In week 3 the best detector had the same F1 on its own facility and on an unseen one. The unseen setting trained on about four times more windows, so two effects were mixed. A first control with one training subset suggested a loss at equal size. This experiment measures both effects properly.

## Design

- **Detectors:** supervised LightGBM (main), Isolation Forest and cross-sensor regression. The LSTM autoencoder is left out: it scored lowest in week 3 and costs the most.
- **`within`:** trained on 12, 24 or 36 windows from the target facility's own past.
- **`lofo`:** trained on 12, 24, 36 or 144 windows, split equally over the four other facilities.
- **Repeats:** five random window subsets, each with its own model seed. Week 3 had one seed.
- **Unchanged:** test windows, injected test faults, calibration windows, features, model settings.

## What is compared

Main metric: macro-F1 with the threshold set to exactly 1% false alarms on clean test windows. This isolates the detector from its threshold. It cannot be used in practice.

- **Facility effect** = `within` at 36 minus `lofo` at 36.
- **Size effect** = `lofo` at 144 minus `lofo` at 36.

AUC, and F1 and false alarms with the normal calibrated threshold, are also reported. Intervals resample test windows, after averaging over the five repeats.

## How it will be read, for the supervised detector

- **A real facility effect:** the 95% interval is above zero in at least 3 of 5 facilities.
- **More facilities help:** the size effect's interval is above zero in at least 3 of 5 facilities.
- Anything else is reported as mixed or not shown.
