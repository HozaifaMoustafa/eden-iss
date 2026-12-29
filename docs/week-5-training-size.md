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

---

# Results

Early results, added after the run. The design above was committed first (`16bbd3a`) and was not changed.

## Answer

**Both effects are real for the supervised detector.** At equal training size, an unseen facility costs 0.135 macro-F1 on average. Four times more data from other facilities gives back 0.060, less than half of the loss.

![Macro-F1 against training size for each facility](../results/training_size.png)

| Facility | Facility effect | 95% interval | Size effect | 95% interval |
|---|---|---|---|---|
| EDEN ISS | 0.217 | 0.201 to 0.233 | 0.020 | 0.016 to 0.023 |
| Cartagena | 0.196 | 0.178 to 0.214 | 0.037 | 0.031 to 0.044 |
| Navarra | 0.121 | 0.113 to 0.129 | 0.091 | 0.086 to 0.095 |
| Álava | 0.091 | 0.083 to 0.100 | 0.082 | 0.076 to 0.089 |
| Bleiswijk | 0.048 | 0.040 to 0.055 | 0.072 | 0.067 to 0.077 |

Both pre-set conditions asked for 3 of 5 facilities. Both hold in 5 of 5. Source: [`training_size_effects.csv`](../results/training_size_effects.csv).

## Details

- **Mean F1 at 1% false alarms:** 0.375 with 36 own windows, 0.241 with 36 windows from elsewhere, 0.301 with 144 from elsewhere ([`training_size.csv`](../results/training_size.csv)).
- **The loss is very uneven.** With 144 windows from elsewhere, Bleiswijk does slightly better than with 36 of its own (by 0.024). EDEN ISS stays 0.197 behind and Cartagena 0.158.
- **More outside data barely helps EDEN ISS:** 0.076 with 36 windows and 0.096 with 144.
- **A shared vendor is not enough.** Cartagena uses the same logging system as Álava and Navarra, and still loses 0.196.
- **More outside data does not fix false alarms.** With the normal threshold, the supervised rate is 7.5% at 36 windows and 8.5% at 144.
- **AUC agrees in 4 of 5 facilities.** For Bleiswijk the interval includes zero (-0.004 to 0.031).
- **Other detectors gain almost nothing from more data.** Cross-sensor regression loses F1 in all five facilities. Isolation Forest loses AUC in all five, but its F1 result is mixed.
- **The five repeats agree.** Mean F1 varies by 0.02 to 0.04 between repeats for the supervised detector, less than the facility effect.

## Limits

- Faults are injected, as in week 3.
- The unseen setting always mixes four sources. This does not show whether four facilities are better than one at equal size.
- A facility's own windows also share its season, crop and sensors. "Facility effect" covers all of these together.
- Compartments of one site recorded on the same days are treated as separate windows, so the intervals are somewhat narrow.
