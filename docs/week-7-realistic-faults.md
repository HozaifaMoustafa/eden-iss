# Weeks 7 to 8: do the results hold for faults closer to published failures?

**Draft design, 31 December 2026. Waiting for Hozaifa's review. Nothing has been run.** Once approved, it is committed as final and not edited afterwards.

## Why

The [comparison with published numbers](fault-statistics.md) showed that the benchmark's faults are sudden, and that some published failures are missing. The main result, that a detector loses accuracy in an unseen greenhouse, may depend on that choice of faults.

## Questions

1. Is accuracy still lost in an unseen greenhouse when the faults are closer to published ones?
2. Does a detector trained on the old faults cope with the new ones?
3. How much does a detector depend on the other reading being healthy?

## The new faults

Each fault starts at a random time in the scored two days and lasts until their end, except the spike. Clean data and history are unchanged. All values are rounded to the same grid as before.

| Fault | Low | Medium | High | Basis |
|---|---|---|---|---|
| Single spike | 3 °C or 10 % RH | 6 °C or 20 % RH | 12 °C or 40 % RH | One in two days, as in one published deployment. Sizes as before |
| Long freeze | 24 hours | 32 hours | 40 hours | "Days" are published, but the scored part is two days long |
| Long noise | as before | as before | as before | At least 24 hours instead of 6 |
| Humidity offset | 3 % RH | 6 % RH | 13 % RH | 3 is a manufacturer's example; 6 and 13 are the range of the buoy outliers |
| Slow response | 1 hour | 3 hours | 6 hours | Time constant of a first-order lag. Published only as "up to several hours" |
| Dry wick | 50% | 75% | 100% | Share of the difference between the two thermometers that is lost. Only the direction is published |
| Bad dry bulb | 1 °C | 2 °C | 4 °C | Temperature is wrong and humidity is recalculated from it, so **both** readings are wrong. Sizes as before |

- The humidity offset and the dry wick affect humidity only.
- The dry wick and the bad dry bulb assume that humidity comes from a psychrometer. This is likely only in Cartagena, so they are reported separately and **do not enter the main average**.
- For question 3, the same dry-bulb error is also injected into temperature alone, with humidity left healthy.

## What is run

- **Detectors:** supervised LightGBM (main), `local_ridge` and `day_difference`.
- **Training faults:** the old set, or the new set without the two psychrometer faults.
- **Training windows:** 36 from the facility itself (`within`), 36 from the four others (`lofo`), and 144 from the four others.
- **Repeats:** five, with different windows and seeds.
- **Unchanged:** test windows, calibration windows, features and model settings.

## How it will be read

Main metric: macro-F1 with the threshold set to exactly 1% false alarms on clean test windows. AUC is reported next to it. Rules 1 and 2 use the main average.

1. **The main result holds** if, trained and tested on the new faults, `within` at 36 windows is better than `lofo` at 36, with a 95% interval above zero in at least 3 of 5 facilities.
2. **The choice of training faults matters** if, with 144 windows from other facilities and tested on the new faults, training on the new set is better than training on the old one in at least 3 of 5 facilities, and by at least 0.02 on average.
3. **The detector depends on a healthy partner** if F1 on temperature is lower when the bad dry bulb corrupts both readings than when it corrupts temperature alone, in at least 3 of 5 facilities, and by at least 0.02 on average. This uses the detector trained on the old faults with 144 windows from other facilities.

Anything else is reported as mixed or not shown. If rule 1 fails, the paper's main claim is limited to sudden faults.

## Traps

- **F1 of the old and new sets cannot be compared.** F1 depends on how many readings are faulty. With 1% false alarms, a perfect hit on a single spike still gives an F1 of only about 0.26.
- **The settings come from published sources, not from the real fault candidates.** Those had been plotted, but not labelled, when this was written.
- **"Closer to published" is not "real".** No source studied a greenhouse.
- **Slow ageing is still not tested.** A four-day window cannot show it.

## To decide before running

1. Are the three sizes of each fault acceptable? The basis is weakest for the slow response, the dry wick and the bad dry bulb.
2. Should the answer about Cartagena's humidity be awaited? It decides how much weight the two psychrometer faults deserve, not whether the main average can be run.
