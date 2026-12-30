# Week 5: does a pretrained forecasting model transfer better?

Design written 30 December 2026, **before running it**. Only the speed of the model was measured first, not its accuracy.

## Why

The [training size](week-5-training-size.md) and [adaptation](week-5-adaptation.md) experiments showed that neither more data from other greenhouses nor a month of data from the new one closes the gap. A foundation model is trained on many unrelated time series and forecasts a new one without further training. It might bring what the other greenhouses do not.

## Design

- **Model:** Chronos-2 (120M parameters), used as released, without fine-tuning. Weights come from the storage of its authors' AutoGluon project; `scripts/forecast.py` checks their SHA-256.
- **Forecasts:** every 2 hours, the next 2 hours are forecast from the previous 48 hours of both temperature and humidity. A forecast never uses later readings. Faulty readings stay in the history, as they would in practice.
- **Why 2 hours:** it keeps the run possible on a CPU. Shorter steps were not tried.

| Name | What it is |
|---|---|
| `foundation` | Distance from the median forecast, divided by the 10–90% forecast range. No greenhouse data is used for training |
| `supervised` | The LightGBM detector of the earlier experiments |
| `supervised_plus` | The same, with three more features from the forecast: the signed error, the score above, and the one-hour mean of the signed error divided by the range |

- `supervised` and `supervised_plus` are trained on the same windows with the same injected faults: 144 windows from the four other facilities (`lofo`), or 36 from the facility itself (`within`). Five repeats with different windows and seeds.
- Injected faults are drawn once per training window, so that forecasts can be reused. The `supervised` numbers will therefore differ slightly from earlier ones.
- **Unchanged:** test windows and injected test faults.

## How it will be read

Main metric: macro-F1 with the threshold set to exactly 1% false alarms on clean test windows. It cannot be used in practice. "Better" means that the 95% interval of the difference is above zero in at least 3 of 5 facilities.

1. **Useful without training:** `foundation` is better than both simple detectors that also need no training, `local_ridge` and `day_difference`.
2. **Can replace training on other greenhouses:** `foundation` is better than `supervised` in `lofo`.
3. **Its features help in an unseen greenhouse:** `supervised_plus` is better than `supervised` in `lofo`, and the mean gain is at least 0.02.
4. **It narrows the gap:** the mean loss, `within` minus `lofo`, is smaller for `supervised_plus` than for `supervised`, with an interval that excludes zero in at least 3 of 5 facilities.

False alarms with thresholds from the training facilities are also reported. Intervals resample test windows after averaging the repeats.

## Known limits

- The model's training data may include public greenhouse data. This cannot be ruled out.
- One model and one setting are tested. A negative result is not a result about all foundation models.

---

# Results

30 December 2026. **Early results, on injected faults.** The design above was not changed.

## Short answer

- **No rule was met.** As used here, the pretrained model neither replaces training on other greenhouses nor closes the gap.
- Its features improve the trained detector in all five unseen greenhouses, but by 0.004 on average. That is too small to matter.

| Macro-F1 at 1% false alarms | Mean | EDEN ISS | Bleiswijk | Álava | Navarra | Cartagena |
|---|---|---|---|---|---|---|
| `day_difference` | 0.113 | 0.170 | 0.114 | 0.063 | 0.113 | 0.103 |
| `foundation` | 0.158 | 0.213 | 0.167 | 0.120 | 0.139 | 0.153 |
| `local_ridge` | 0.163 | 0.240 | 0.192 | 0.083 | 0.162 | 0.137 |
| `supervised`, unseen | 0.304 | 0.101 | 0.432 | 0.356 | 0.385 | 0.245 |
| `supervised_plus`, unseen | 0.308 | 0.103 | 0.436 | 0.366 | 0.387 | 0.249 |
| `supervised`, own past | 0.371 | 0.261 | 0.432 | 0.386 | 0.372 | 0.402 |
| `supervised_plus`, own past | 0.379 | 0.279 | 0.433 | 0.392 | 0.385 | 0.407 |

"Unseen" uses 144 windows from the other four facilities; "own past" uses 36. The two differ in training size, so their difference is not the pure effect of the facility.

## The rules set before the run

| Rule | Result |
|---|---|
| 1. Useful without training | **Not met.** Better than `day_difference` in 5 of 5 facilities, but better than `local_ridge` only in Álava |
| 2. Can replace training on other greenhouses | **Not met.** Better only in EDEN ISS, worse in the other four |
| 3. Its features help in an unseen greenhouse | **Not met.** Better in 5 of 5, but the mean gain is 0.004 and the rule asked for 0.02 |
| 4. It narrows the gap | **Not met.** The gap is smaller only in Álava, larger in EDEN ISS and Navarra |

## Seen after the run

These were not planned comparisons. They are leads, not findings.

- **Spikes:** `foundation` reaches 0.75 on spikes, against 0.47 for `supervised` in unseen facilities. It is weak on everything else: 0.02 to 0.09. Faulty readings stay in its history, so it may learn to expect a frozen or drifting sensor. This was not tested.
- **False alarms:** with thresholds from the other facilities, `foundation` gives 1.0% on average and 1.9% at worst. `supervised` gives 8.3% and 23.7%. Its F1 is much lower, 0.157 against 0.424.

## Limits

- One model, one 2-hour step and one way to turn forecasts into a score were tried. Other settings may do better.
- Intervals cover the choice of test windows, not the choice of facilities or settings.
- Faults are injected.

Sources: [`foundation.csv`](../results/foundation.csv), [`foundation_effects.csv`](../results/foundation_effects.csv), [`foundation_alarms.csv`](../results/foundation_alarms.csv). Results per fault are printed by `scripts/report_foundation.py`.
