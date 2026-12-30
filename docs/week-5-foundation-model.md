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
