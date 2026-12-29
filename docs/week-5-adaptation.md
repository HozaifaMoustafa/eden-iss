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

---

# Results

Early results, added after the run. The design above was committed first (`0512122`) and was not changed.

## Answer

**The main method failed, and no length up to 32 days was enough.** Giving the new days half of the weight made the detector worse in four of five facilities at 4, 8 and 16 days.

![Macro-F1 against recorded days from the new greenhouse](../results/adaptation.png)

| Mean macro-F1 at 1% false alarms | 0 days | 4 | 8 | 16 | 32 |
|---|---|---|---|---|---|
| `weighted` (main method) | 0.301 | 0.252 | 0.259 | 0.284 | 0.315 |
| `pooled` | 0.301 | 0.316 | 0.320 | 0.328 | 0.341 |
| `own_only` | | 0.075 | 0.108 | 0.155 | 0.199 |

For reference, 36 own windows (144 days) spread over the facility's whole past give 0.375.

Sources: [`adaptation.csv`](../results/adaptation.csv), [`training_size.csv`](../results/training_size.csv).

## The rules set before the run

| Rule | Result |
|---|---|
| Adaptation helps (`weighted` above `source` in 3 of 5) | **Not met** at any length: only EDEN ISS gains |
| Enough days (within 0.02 of 0.375) | **Not met**: 0.315 at 32 days |
| Other greenhouses are still useful (`weighted` above `own_only` in 3 of 5) | **Met** at every length, 5 of 5 |
| False alarms at most 2% on average | **Not met**: the lowest is 2.7% |

## Simple pooling, compared after seeing the results

`pooled` was part of the design, but its comparison with `source` was added after the run. It should be read as a lead to confirm.

- Its interval against `source` is above zero in all five facilities at 16 and 32 days.
- **Most of the gain is EDEN ISS:** 0.127 at 32 days, from 0.096 to 0.223. Navarra gains 0.037, and the other three between 0.011 and 0.014.
- At 32 days its mean gain of 0.040 is about half of the 0.074 gap to the reference.

## False alarms

| Mean rate, usable thresholds | 0 days | 4 | 8 | 16 | 32 |
|---|---|---|---|---|---|
| `source_reset` | 8.5% | 6.3% | 4.9% | 4.0% | 3.0% |
| `weighted` | 8.5% | | 3.6% | 2.7% | 2.7% |

At 0 days, both are the `source` model with its original threshold.

- **EDEN ISS improves the most:** from 24.3% to 2.1% at 32 days, by resetting the threshold alone.
- **Cartagena does not improve much:** it stays at about 8%. All its blocks come from one of its three units, which may be part of the reason. This was not tested.
- Fewer false alarms cost detections: F1 with these thresholds falls from 0.423 to 0.340 (`source_reset`) and 0.328 (`weighted`) at 32 days.

## Limits

- **The starting date matters.** For EDEN ISS at 32 days, `weighted` ranges from 0.106 to 0.304 over the five blocks ([`adaptation_by_start.csv`](../results/adaptation_by_start.csv)). The intervals do not include this.
- The five blocks overlap in Cartagena and Bleiswijk, so their ranges are too narrow.
- The reference uses windows from many seasons. A block of 32 days sees one. This experiment does not separate the amount of data from the variety of seasons.
- Only one weight was tried. A smaller weight may do better than both methods, but choosing it needs data other than the test windows.
- Faults are injected, and the new days are assumed to be free of real faults.
