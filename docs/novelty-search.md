# Novelty search for gate G5

29 December 2026. Gate G5 asks whether a paper already tests agricultural sensor fault detection on an unseen facility.

**Status: open.** No such paper was found in about 120 Google Scholar results. Choe and Lee 2025 was then read in full and does not close the gap. One paper still has to be checked. The abstract of Shekarian et al. 2024 shows no test on an unseen greenhouse, but its data and validation sections have not been read.

## What was searched

Google Scholar, first three pages of each query, about ten results per page. Scopus and Web of Science were not searched.

| # | Query | Years |
|---|---|---|
| 1 | `greenhouse sensor fault detection ("cross-facility" OR "unseen greenhouse" OR "transfer learning" OR "domain adaptation")` | 2019 on |
| 2 | `agriculture sensor ("fault detection" OR "anomaly detection") ("leave-one-site-out" OR "cross-site" OR "unseen site")` | 2019 on |
| 3 | `("vertical farm" OR "plant factory" OR "controlled environment agriculture") sensor ("fault detection" OR "anomaly detection")` | 2019 on |
| 4 | `"Shekarian" greenhouse sensor fault` | any |

Results were screened by title and snippet. The closest ones were then looked up. **None of the papers below was read in full, except Lamhour et al. (IJPHM) and Choe and Lee.** "Abstract" means the publisher's abstract was read. "Summary" means only a search engine's summary was read, which can be wrong.

## Must be read before closing the gate

| Paper | What is known | Basis | What to check |
|---|---|---|---|
| [Shekarian et al. 2024](https://doi.org/10.1016/j.compag.2024.109198), paywalled | Predicts each of six readings from the other sensors with 1D CNNs, to replace faulty ones. Describes one IoT platform and calls other agricultural environments a "potential" application. No unseen greenhouse is mentioned. A search summary says the data came from the University of Guilan's greenhouse | Abstract, part of the introduction, and a summary | The data and validation sections: number of greenhouses, and how the test data was split |

## Read in full: Choe and Lee 2025

[Artificial Intelligence-Based Anomaly Detection Technology for Equipment Condition Monitoring in Smart Farms](https://doi.org/10.3390/app152312843), Applied Sciences 15(23), 12843.

- **It does not test on an unseen site.** Data comes from three commercial greenhouse sites (p. 13), but the only split described is by time: 70% training, 15% validation, 15% test (p. 32). No result is reported per site.
- **It names the problem without measuring it:** "the performance of pre-trained models may not transfer perfectly" (p. 38). Its limitations restrict the results to the devices and Korean greenhouses studied (p. 43).
- **It reports no precision, recall or F1 for sensor faults**, although they are listed as metrics (p. 32).
- **It is useful as motivation:** its table of 1,536 farms lists erroneous humidity data for 672 of them, about 43% (p. 9).
- **It has real sensor replacements**, which this project lacks. The data is not public. The paper says it is available on request, subject to confidentiality.

## Close, and to be cited

| Paper | What it does | Basis | Why it does not close the gap, as far as known |
|---|---|---|---|
| [Lamhour et al. 2026, IJPHM](https://papers.phmsociety.org/index.php/ijphm/article/download/5171/3048) | Fault injection, detection and repair | Full text | One greenhouse |
| [Rahman et al. 2026](https://doi.org/10.3390/agronomy16202046) | Two-layer signal validation | Abstract | One small vertical farm, 10 days |
| [Ali et al. 2026](https://doi.org/10.3390/agriculture16232608) | Classifies normal, drift, spike and failure; macro-F1 0.624 | Abstract | One lab-scale vertical farm. Asks for validation on natural faults |
| [Shu and Yang 2026](https://doi.org/10.3390/fi18040205) | CNN-LSTM with an extreme-value threshold | Abstract | The abstract mentions no second site |
| [DriftWatch-CEA 2025](https://doi.org/10.1109/time-e68804.2025.11512866) | Drift detection from agreement between nodes | Summary | One container farm with 27 nodes |
| [Pita et al. 2021](https://doi.org/10.1109/ropec53248.2021.9668013) | Greenhouse faults with deep learning and computer vision. The Scholar snippet mentions transfer learning to a new dataset | Summary | Appears to be simulation. Unseen-site testing not confirmed |
| [Jeong et al. 2026](https://doi.org/10.1109/icaiic68212.2026.11454230) | Image and sensor fusion. The Scholar snippet mentions cross-facility analysis | Summary | Appears to be a design proposal without experiments |
| [Abdullah and Alduais 2026, comparative study](https://doi.org/10.1109/cspa68262.2026.11517729) | Seven models for soil moisture anomalies | Abstract | One public dataset and a stratified split. Anomalies are moisture values outside a band, not sensor faults |
| [Abdullah and Alduais 2026, leakage-safe evaluation](https://doi.org/10.1109/agreta71515.2026.11792392) | A small neural network for the same soil moisture task | Abstract | One public dataset and a stratified split. The anomaly labels come from a rule on the moisture value, not from sensor faults |
