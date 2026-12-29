# Weeks 1 to 3: early results

29 December 2026. **These are early results, before the week 4 decision.** The question, protocol and gates are in [project-plan.md](project-plan.md). Faults are injected, not real.

## Short answer

- Gates G1 to G4 pass. G5 (novelty) is still open, so there is no final decision yet.
- The best detector finds under half of the faulty time in an unseen greenhouse (macro-F1 0.43).
- The clearest failure is false alarms. With thresholds aimed at 1%, the best detector raises 8.0% on average in unseen greenhouses and 23.7% in the worst one.
- A short unlabeled sample from the new greenhouse brings false alarms back to 1.4%, but F1 falls to 0.31.

![Macro-F1 and false alarm rate per detector and setting](../results/transfer.png)

## Main table

Mean over five facilities, two channels, six fault types and three severities. Source: [`summary.csv`](../results/summary.csv).

| Detector | F1 within | F1 lofo | F1 lofo_recal | AUC within | AUC lofo | False alarms lofo | Worst facility |
|---|---|---|---|---|---|---|---|
| Supervised LightGBM | 0.430 | 0.430 | 0.308 | 0.816 | 0.771 | 8.0% | 23.7% |
| Rules | 0.251 | 0.251 | 0.251 | 0.604 | 0.604 | 8.0% | 22.7% |
| Local ridge | 0.221 | 0.216 | 0.173 | 0.698 | 0.698 | 2.2% | 4.1% |
| Isolation Forest | 0.176 | 0.145 | 0.162 | 0.739 | 0.687 | 1.7% | 4.1% |
| Cross-sensor | 0.130 | 0.108 | 0.053 | 0.618 | 0.547 | 6.2% | 17.8% |
| 24-hour difference | 0.109 | 0.090 | 0.117 | 0.708 | 0.708 | 1.6% | 5.6% |
| LSTM autoencoder | 0.059 | 0.074 | 0.079 | 0.564 | 0.553 | 1.0% | 2.8% |

`within`: trained on the target facility's own past. `lofo`: trained on the other four facilities. `lofo_recal`: the same, with the threshold reset on unlabeled past data from the target.

## What the equal F1 hides

The best detector scores 0.430 in both `within` and `lofo`. That does not mean it transfers for free:

1. **It has more false alarms.** With every threshold set to exactly 1% false alarms, F1 is 0.382 within and 0.309 on unseen facilities ([`matched_fpr.csv`](../results/matched_fpr.csv)).
2. **It has about four times more training data.** With the same number of training windows (48), F1 on unseen facilities is 0.356, and 0.247 at matched false alarms ([`control_same_size.csv`](../results/control_same_size.csv)). This control was added after seeing the results.

So data from more facilities compensates for part of the loss. The planned protocol mixes these two effects, and later weeks must separate them.

## Results by fault type

F1 of the supervised detector on unseen facilities. Source: [`summary_by_fault.csv`](../results/summary_by_fault.csv).

| Stuck | Spike | Quasi-stuck | Noise | Bias | Drift |
|---|---|---|---|---|---|
| 0.71 | 0.62 | 0.57 | 0.33 | 0.23 | 0.11 |

Bias and drift stay hard for every detector. When one fault type is left out of training, the same model does much worse on it: stuck falls from 0.71 to 0.34 and noise from 0.33 to 0.02 ([`unseen_fault.csv`](../results/unseen_fault.csv)). It mostly recognizes the faults it was shown.

## Gates

| Gate | Result | Evidence |
|---|---|---|
| G1 Data | Pass | 31 to 40 test windows per facility |
| G2 Headroom | Pass | Best `lofo` macro-F1 is 0.430, limit 0.80 |
| G3 Signal | Pass | Both conditions hold. See the note below |
| G4 Precision | Pass | Largest half-width 0.038, limit 0.05. It is 0.044 when periods are resampled |
| G5 Novelty | **Open** | Shekarian et al. 2024 and a Scopus or Google Scholar search |

**Note on G3.** The gate as written also counts gaps where the unseen facility scored *better*. Counting only losses, Isolation Forest loses F1 in 4 of 5 facilities, cross-sensor in 3, the LSTM autoencoder in 2 and the supervised model in 1. The gate still passes, but the evidence is about false alarms more than F1.

## Limits

- All faults are injected. No facility publishes sensor fault labels.
- Clean windows may hold real faults that nobody labeled. Some "false alarms" could be true.
- All values are rounded to 0.1 °C and 0.5 % RH. EDEN ISS temperature is recorded more finely and its climate is very stable, so rounding creates long flat stretches there. The rules raise 25.7% false alarms on it. A finer grid should be tested.
- Saturated humidity looks stuck. The rules raise 22.8% false alarms on Cartagena humidity.
- The three Spanish sites share one logging system, so they count for less than three independent facilities.
- The deep model is one small LSTM autoencoder. It is not a verdict on deep learning.
- One random seed. Intervals cover the choice of windows, not training randomness.

## Reproduce

Run [`notebooks/weeks_1_to_3.ipynb`](../notebooks/weeks_1_to_3.ipynb), or follow the README.
