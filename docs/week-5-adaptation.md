# Week 5: how many days from the new greenhouse are enough?

Design written 29 December 2026, **before running it**.

## Why

The [training size experiment](week-5-training-size.md) showed that an unseen greenhouse costs F1, and that more data from other greenhouses gives back less than half of it. The practical question is what a few days of data from the new greenhouse itself can do.

## Design

- **Detector:** supervised LightGBM, with the settings of week 3.
- **Adaptation data:** 4, 8, 16 or 32 recorded days (1, 2, 4 or 8 windows) from one unit of the new facility, taken from its past, before the test period. The windows follow each other. Recording gaps are allowed, up to twice the recorded length in total for the 32-day block. Shorter periods are the first days of the same block.
- **These days are assumed to be free of faults.** Faults are injected into them, as for all training data.
- **Repeats:** five blocks with different starting dates, each with its own model seed.
- **Unchanged:** test windows and injected test faults.

| Name | Training data |
|---|---|
| `source` | 144 windows from the four other facilities, no adaptation |
| `pooled` | the same plus the new days, every window with equal weight |
| `weighted` | the same plus the new days, which get half of the total weight |
| `own_only` | the new days alone |

`weighted` is the main method. The half is a fixed choice and is not tuned.

## Thresholds

1. **Main metric:** macro-F1 with the threshold set to exactly 1% false alarms on clean test windows, as in the training size experiment. It cannot be used in practice.
2. **Usable in practice:**
   - `source_reset`: the `source` model, with its threshold set on the new days.
   - `weighted`, from 8 days: the threshold comes from the new days by two-fold cross-fitting, so no window is scored by a model that trained on it.

## How it will be read

- **Adaptation helps at a given length:** the 95% interval of `weighted` minus `source` is above zero in at least 3 of 5 facilities.
- **Enough days:** the shortest length where the mean F1 of `weighted` is within 0.02 of 0.375, the result with 36 own windows spread over the facility's whole past.
- **Other greenhouses are still useful:** the interval of `weighted` minus `own_only` is above zero in at least 3 of 5 facilities.
- **False alarms are under control:** the mean rate is at most 2% with a threshold that is usable in practice.

If a length does not meet a rule, that is reported as it is. Intervals resample test windows after averaging the repeats, so the effect of the starting date is reported separately as a range.
