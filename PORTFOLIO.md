---
title: Eden ISS
status: In research · since Apr 2025
building: true
summary: Greenhouse sensors drift, freeze and fail. If a fault detector learns on some greenhouses, does it still work in one it has never seen? This project tests that on public data from five facilities.
stack: [Python, NumPy, pandas, PyArrow, scikit-learn, LightGBM, PyTorch, Matplotlib, pytest, Jupyter]
updated: 2027-01-01
---

"Eden ISS" is a working title. This is an independent project, not part of DLR's EDEN ISS.

## Done

- Research plan with five go/no-go gates, written before any result was computed (commit `c49237f`).
- Data pipeline for five facilities, with 31 to 40 four-day test windows each (counted in `results/windows.csv`, commit `b2977ce`).
- Six types of injected fault at three severities, and seven detectors (code and 41 passing tests, commit `e34319b`).
- Early result: in unseen greenhouses, the best detector reaches a macro-F1 of 0.43. This is the mean over five facilities, each tested by a model trained on the other four (`results/summary.csv`, commit `b2977ce`).
- Early result: that detector's false alarm rate is 8.0% on average against a 1% target, measured on windows without injected faults (`results/summary.csv`, commit `b2977ce`).
- Early result: four of the five gates pass (`results/gates.csv`, commit `b2977ce`). The fifth, novelty, is still open.
- Early result: at equal training size, moving to an unseen greenhouse costs the best detector 0.135 macro-F1 on average, and four times more data from other greenhouses gives back 0.060. Measured at 1% false alarms, five repeats, five facilities (`results/training_size_effects.csv`, commit `3d6c1ea`).
- Early result: 32 days of data from the new greenhouse were not enough. The planned method reached a mean macro-F1 of 0.315, against 0.301 without those days and 0.375 for a detector trained on the greenhouse's own past. Measured at 1% false alarms, five repeats, five facilities (`results/adaptation.csv` and `results/training_size.csv`, commit `58dc226`).
- Early result: a pretrained forecasting model (Chronos-2, used without training) did not help in a useful way. Adding its forecasts to the best detector raised macro-F1 in unseen greenhouses from 0.304 to 0.308. Measured at 1% false alarms, five repeats, five facilities (`results/foundation.csv`, commit `03e1654`).
- Early result: humidity logged in the Cartagena greenhouses is within 2 % RH of the value calculated from the two thermometers in 97% to 98% of 5-minute readings, so one bad thermometer may corrupt both readings (`scripts/check_psychrometer.py`, commit `85563a3`).

## Now

- Week 4 decision: a Google Scholar search found no paper that already does this ([notes](docs/novelty-search.md)). One paper still has to be checked in full before the final decision. Its author has been asked.
- Labelling candidates for real faults: rules fixed first, then two people and an expert label separately; the expert is still to be found ([rules](docs/real-faults.md)).
- Comparing the injected faults with published sensor failure numbers ([first version](docs/fault-statistics.md)).
- Conference abstract draft.

## Next

- Confirm whether simply adding the new days to the training data helps.
- Repeat the main experiment with faults closer to published failures ([draft design](docs/week-7-realistic-faults.md), waiting for review).
- Test the detectors on the labelled real fault candidates.
- Paper draft, a frozen release, then a Streamlit demo.

## Data sources

- EDEN ISS, Antarctica: [Zenodo 11485183](https://zenodo.org/records/11485183). Owner: German Aerospace Center (DLR). Licence: CC BY 4.0.
- Bleiswijk, Netherlands: [4TU.ResearchData](https://data.4tu.nl/datasets/fa102772-32db-4b30-bace-12f2016722ce). Owner: Wageningen University & Research. Licence: CC BY 4.0.
- Álava, Spain: [Zenodo 21037153](https://doi.org/10.5281/zenodo.21037153). Owner: a commercial grower the source does not name; published by a team at Universitat Politècnica de València. Licence: CC BY 4.0.
- Navarra, Spain: same dataset, publisher and licence as Álava.
- Cartagena, Spain: same dataset, publisher and licence as Álava.

## Identity

- Mark: [brand/mark.svg](brand/mark.svg).
- Idea: a detector stands at the door of a greenhouse it has never entered.
- Background: `#123524`
- Main: `#dff0d8`
- Second: `#ff9d5c`
- Text: `#f4faf1` (contrast 12.7:1 on the background)

## For the portfolio

- The question: does a sensor fault detector still work in a greenhouse it has never seen?
- Five facilities: one in Antarctica, one in the Netherlands and three in Spain.
- The go/no-go gates were fixed before seeing any result ([plan](docs/project-plan.md)).
- Charts and tables come after the week 4 decision.
