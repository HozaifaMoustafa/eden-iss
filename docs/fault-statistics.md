# How do real temperature and humidity sensors fail?

First version, 31 December 2026. It compares published numbers with the faults injected in this benchmark. Nothing in the benchmark was changed.

## Short answer

- **The injected drift is a sudden failure, not ageing.** Published ageing is a few % RH per year. The benchmark injects 5 to 20 % RH within one day.
- **The injected spikes are more frequent** than in the two deployments where a frequency was found.
- **In Cartagena, humidity appears to be calculated from two thermometers.** One bad thermometer would then corrupt temperature and humidity together. The benchmark always keeps the other reading healthy.
- **Sensor models, installation dates and replacement dates are not in the files published with any of the three datasets.** The age of a sensor cannot be known from them. The papers that describe the datasets were not all checked.

## Published numbers

Only sources that were opened. None of them studied a greenhouse.

| Fault | What was found | Kind of evidence | Source |
|---|---|---|---|
| Humidity ageing, capacitive | Typically 0.25 to 0.5 % RH per year; about 1 % RH per year for resistive sensors | Manufacturer | [Texas Instruments](https://www.ti.com/lit/ta/sszt152/sszt152.pdf) |
| Humidity ageing, one current model | Typically below 0.2 % RH per year | Manufacturer | [Sensirion SHT4x](https://sensirion.com/resource/datasheet/sht4x) |
| Humidity drift, in use at sea | RMS 2.72 % RH between calibrations (201 pairs, 476 days apart on average). Another 21 pairs, 9%, differed by 6 to 13 % RH and were left out as outliers | Measured | [NOAA ATLAS buoys](https://www.pmel.noaa.gov/pubs/PDF/lake2569/lake2569.pdf) |
| Temperature drift, in use at sea | RMS 0.157 °C between calibrations (225 pairs, 506 days apart on average) | Measured | same |
| Offset after long high humidity | For example +3 % RH after 60 hours above 80 % RH. It goes away by itself | Manufacturer | [Sensirion SHT4x](https://sensirion.com/resource/datasheet/sht4x) |
| Slow response | Dirt on the sensor or its filter was the probable cause. Readings may lag by up to several hours | Authors' judgement | [NOAA ATLAS buoys](https://www.pmel.noaa.gov/pubs/PDF/lake2569/lake2569.pdf) |
| Psychrometer with a dirty or dry wick | Wrong humidity. A dry wick makes the wet-bulb temperature rise, so humidity reads too high | Guidance | [US National Park Service](https://www.nps.gov/subjects/museums/upload/03-01_508.pdf) |
| Spikes | About 0.01% of temperature readings at 64 weather stations over six months; above 0.07% at one station. In another deployment, about once in two days | Rules and visual inspection | [Sharma et al. 2010](https://qed.usc.edu/papers/SharmaGG10.pdf) |
| Noise together with a constant value | 15 to 35% of readings in two deployments. In one of them the batteries ran out, and the faults lasted for days | same | same |

## Compared with the injected faults

| Fault | Injected here | Compared with the sources |
|---|---|---|
| Drift | 1 to 4 °C or 5 to 20 % RH, growing over 24 hours | Much faster and mostly larger than ageing |
| Bias | 1 to 4 °C or 5 to 20 % RH for 24 hours | The larger sizes are far above normal ageing. A real offset may also last for months |
| Stuck | 3, 8 or 24 hours | Days have been observed |
| Spike | 1, 2 or 4% of readings | 0.01% on average in one deployment |
| Noise | 6 hours | Days have been observed |
| Slow response | Not injected | Missing |
| One cause, two bad readings | Not injected | Missing |

**What this means:** the results say how well sudden, visible failures are detected. They say nothing about slow ageing. A window of 4 days probably cannot show an error that grows by a few % RH per year.

## Is the humidity in Cartagena calculated?

The dataset describes the wet-bulb temperature as "measured by a psychrometer". `scripts/check_psychrometer.py` calculates humidity from the dry- and wet-bulb temperatures and compares it with the logged humidity, on 5-minute data with humidity between 5 and 98 %.

| Unit | Readings | Median absolute difference | Within 2 % RH |
|---|---|---|---|
| comp0 | 49,258 | 0.50 % RH | 96.8% |
| comp1 | 109,208 | 0.46 % RH | 98.3% |
| comp2 | 67,522 | 0.49 % RH | 97.0% |

- **Reading:** this agreement is what a calculated humidity would give. It is not proof: two accurate, separate sensors could also agree. The research group has to confirm it.
- **If it is calculated:** at 25 °C and 70 % RH, a dry bulb that reads 1 °C too high gives a humidity 6 points too low. A wet bulb that reads 1 °C too high gives about 7 points too much.
- The two dry-bulb columns are identical in 99.9% of readings. They are not two independent sensors.
- Álava and Navarra have no wet-bulb columns, so this cannot be checked there.

This may be one reason for the many false alarms in Cartagena. That was not tested.

## Suggestions, not decisions

1. **State the limit in the paper:** sudden failures, not ageing.
2. **A second set of injected faults,** designed before running: rarer spikes, longer stuck periods, slow response, and one bad thermometer that corrupts both readings.
3. **Ask the data owners** for sensor models, installation dates and replacements.

## Still open

- No failure statistics for greenhouse sensors were found in a few searches. That does not mean there are none.
- Two studies of drift in humid air were seen only as search results: [one on weather-service sensors](https://www.researchgate.net/publication/316263917_A_methodology_for_study_of_in-service_drift_of_meteorological_humidity_sensors) and [one laboratory study](https://ieeexplore.ieee.org/document/8309330/). They are not used above.
