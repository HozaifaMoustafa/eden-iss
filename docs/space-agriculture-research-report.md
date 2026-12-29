# Space agriculture and controlled environment agriculture (CEA): field map and project choice

Research date: 28 December 2026. Updated 29 December 2026 with a wider competitor search and a third data source.

**How to read this report**

- ✅ **Verified**: I opened the source, and it is linked.
- 🔬 **Measured**: I downloaded the data or queried the API and computed the figure.
- 📄 **Abstract only**: I read the abstract, not the full paper.
- 💡 **Opinion or suggestion**: not a published fact.
- ❓ **Uncertain or not found**.

arXiv papers were opened through `export.arxiv.org`, and PMC papers through PMC's official open-access copy on AWS. Links here point to the usual pages for the same papers.

---

## Summary

💡 Recommended project: **an open benchmark for sensor fault detection across facilities**. Train on one facility (for example, the Wageningen greenhouses) and test on a very different one (EDEN ISS in Antarctica).

Why this one:

1. The closest published paper studied **one greenhouse for 34 days** and states that generalization to other farms, sensor models, seasons or climates "is not demonstrated" ([IJPHM 2026](https://papers.phmsociety.org/index.php/ijphm/article/download/5171/3048)) ✅
2. The EDEN ISS data has quality problems that its dataset page does not mention (section 2.1) 🔬
3. The time series needed total about 165 MB of downloads, so a free cloud CPU is enough 🔬

The current plan is in [project-plan.md](project-plan.md) and the first results are in [weeks-1-to-3-results.md](weeks-1-to-3-results.md).

---

## 1. Map of the field

### Main problems

| Problem | Evidence |
|---|---|
| **Crew time**: tending greenhouse crops in Antarctica took about 23 crewmember-hours per week on average | ✅ [Landon et al. 2025](https://pmc.ncbi.nlm.nih.gov/articles/PMC12559293/) |
| **Remote monitoring**: crews cannot be experts in everything, so they need support from the ground and early detection of problems | ✅ [Zeidler et al. 2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6883354/) |
| **No ground truth for faults**: there is no clear definition of an unhealthy system state, and there are no labels | ✅ [Rewicki et al. 2024](https://arxiv.org/abs/2406.09825) |
| **Sensor reliability and autonomy**: autonomous systems need backup strategies for sensor failure | ✅ [Maree et al. 2025](https://pmc.ncbi.nlm.nih.gov/articles/PMC12299141/) |
| **Plant response to spaceflight**: changes in cell wall remodeling, oxidative stress, defense and photosynthesis | ✅ [Manzano et al. 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC9287483/) |
| **Comparing spaceflight experiments is hard**: assay type and hardware confound the comparison | 📄 [Barker et al. 2023](https://doi.org/10.1038/s41526-023-00247-6) |
| **The lab-to-field gap in disease images** | ✅ [PlantDoc](https://arxiv.org/abs/1911.10317), [Noyan 2022](https://arxiv.org/abs/2206.04374) |

### Key labs

These names come from author affiliations in the sources I opened, so the list is not complete.

- **DLR (Germany)**: the EDEN group in Bremen (the greenhouse itself) and the Institute of Data Science in Jena (telemetry analysis). The next step is [EDEN LUNA](https://doi.org/10.32865/2346/98943), which refurbishes the greenhouse for the LUNA facility in Cologne 📄
- **Wageningen University & Research**, Greenhouse Horticulture unit in Bleiswijk: runs the Autonomous Greenhouse Challenge (AGC).
- **NASA Kennedy Space Center**: Veggie and crop production experiments ([ISS tomato paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC13123239/)).
- **University of Florida** (Paul, Ferl) and **University of Wisconsin–Madison** (Gilroy, Barker): space plant biology.
- **CSIC Madrid** and the **Chinese Academy of Sciences in Shanghai**: altered-gravity research and reviews.

### What to read first, in order

1. [Unraveling Anomalies in Time](https://arxiv.org/abs/2406.09825): the core paper on EDEN ISS telemetry.
2. [From Faulty Greenhouse Sensors to Usable Training Data](https://papers.phmsociety.org/index.php/ijphm/article/download/5171/3048): the closest competitor to the recommended idea.
3. [Results of the 4th Autonomous Greenhouse Challenge](https://pmc.ncbi.nlm.nih.gov/articles/PMC12299141/): data and context for autonomous greenhouses.
4. [Exploring plant responses to altered gravity](https://pmc.ncbi.nlm.nih.gov/articles/PMC12177493/): a 2025 review of the biology.
5. [Thermal-GEMs](https://arxiv.org/abs/2604.16443): transfer learning and foundation models for building thermal dynamics. The method is close to what this project needs.

---

## 2. Dataset comparison

| Dataset | Content | Size | Labels | License | Known limitations |
|---|---|---|---|---|---|
| [EDEN ISS 2020](https://zenodo.org/records/11485183) ✅ | 97 sensors (air, light, nutrients, thermal), every 5 minutes through 2020 | 36 MB zipped, 105,119 readings per sensor | None | CC BY 4.0 | One year, no crop data, plus the quality problems below |
| [AGC 1, cucumber, 2018](https://data.4tu.nl/datasets/c362564b-bc9e-40ec-856b-b616bb909183) ✅ | Climate, irrigation, set points and harvest in 6 compartments | 9 MB | Harvest, resource use | CC0 | No fault labels |
| [AGC 2, cherry tomato, 2019](https://data.4tu.nl/articles/_/12764777/2) ✅ | Climate, actuators, requested and realized set points, and fruit quality; 6 months, 6 compartments | 8.4 MB (7z file) | Harvest, quality | CC0 | No fault labels |
| [AGC 3, lettuce, 2022](https://data.4tu.nl/datasets/95b19407-d3ef-404c-a613-083dd13a383f) ✅ | Time series, 388 RGB and 388 depth images with ground truth, and daily images | 45 GB | Image ground truth | CC BY 4.0 | Two very large zip files, with no separate time-series download |
| [AGC 3, online-phase images](https://data.4tu.nl/articles/_/15023088) ✅ | 388 RGB and 388 depth images | 886 MB | Image ground truth | CC BY 4.0 | Images only, and few of them |
| [AGC 4, dwarf tomato, 2024](https://data.4tu.nl/datasets/fa102772-32db-4b30-bace-12f2016722ce) ✅ | Climate, control and weather every 5 minutes, plus RGBD images | 6 MB time series, 31 GB images | Manual harvest data | CC BY 4.0 | 6–14% missing values in the compartment files 🔬 |
| [AGC 4, pre-trial](https://data.4tu.nl/datasets/e1ee9de9-6ce9-4502-a37c-34b5b1372bed) ✅ | 479 individually imaged plants, plus climate | 12 GB | Height, fresh weight, leaf area, red fruit count | CC BY 4.0 | One compartment, two months |
| [Commercial greenhouses in Spain](https://doi.org/10.5281/zenodo.21037153) ✅ ([paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC13718677)) | Climate, set points, actuators and weather from 3 sites and 6 compartments, about 1-minute raw data, 2021–2026 | 124 MB | None | CC BY 4.0 | The logger writes only when a value changes, see section 2.2 |
| [NASA OSDR](https://osdr.nasa.gov/bio/repo) ✅ | Mostly gene expression. The term "plant" returns 81 studies: about 58 on plants, and most of the rest on microbes 🔬 | Varies widely | Flight or ground, and experimental factors | "No restrictions", per the [AWS registry](https://github.com/awslabs/open-data-registry/blob/main/datasets/nasa-osdr.yaml) | Mostly Arabidopsis, small samples, hardware effects |
| [PlantVillage](https://github.com/spMohanty/PlantVillage-Dataset) ✅ | 54,306 images, 14 crops, 26 diseases | Not checked | Disease class | ❓ None found in the README, and no LICENSE file at the root | Lab images, background bias |
| [PlantDoc](https://github.com/pratikkayal/PlantDoc-Dataset) ✅ | 2,598 images, 13 plant species | Not checked | Disease class; a separate object-detection version exists | CC BY 4.0 | Images scraped from the internet |

Notes on OSDR 🔬:

- Searching "Veggie" returned 23 studies, and "Advanced Plant Habitat" returned only 2. Text search probably misses studies, so do not treat these as official counts.
- Do not download raw data. The ISS tomato study (OSD-767) is 599 GB in total, but its ready-made counts table is 4.5 MB.

### 2.1 Problems I found in EDEN ISS 🔬

I downloaded and profiled all 97 files. The dataset page mentions none of the following:

- **Hidden gaps.** There are no NaN values, but **every** sensor is frozen at the same time on three occasions: 62.2 hours (27–30 October), 5.2 hours (28 September) and 1.3 hours (30 April). All three end exactly at midnight. My interpretation 💡: recording stopped, and the gap was filled with the last value.
- **A duplicated file.** `ams-feg/temp-gl` and `tcs/temp-ams_2` are identical, so there are 96 distinct series, not 97.
- **A likely error code.** That same series reads -9.99 for its first 10,198 readings (9.7% of the year, about 850 hours without a break).
- **Physically impossible values.** These include 1048.7% relative humidity, an electrical conductivity of -101 and negative CO2.

This matters because a model will either learn the freezes as normal or flag them as anomalies with no known cause. A keyword search of the original paper's text found no description of gap filling.

### 2.2 Problems I found in the Spanish greenhouse data 🔬

- **Most missing humidity is not missing.** Consecutive logged values are almost never equal, so the logger appears to write a value only when it changes. Long humidity gaps come mostly after a 100% reading. In Cartagena compartment 0, 60% of the processed humidity series is missing, and for 95% of those slots the last logged value was 99% or higher. Dropping these rows removes the most humid nights.
- **The paired indoor temperature series in Cartagena are one sensor logged twice.** Simultaneous readings agree in more than 99.9% of cases, so they give no independent check.
- **The processed files have outliers removed**, so fault detection should start from the raw files.
- **Outdoor humidity for Navarra is not a sensor.** The paper says it comes from the Open-Meteo weather API.

---

## 3. What has been done, and the open gaps

### EDEN ISS
- ✅ [Rewicki 2024](https://arxiv.org/abs/2406.09825): two unsupervised methods (MDI and DAMP), then clustering into anomaly types, with [open code](https://gitlab.com/dlr-dw/unraveling-anomalies-in-time). The authors leave root-cause analysis to future research.
- ✅ [Rewicki 2025](https://arxiv.org/abs/2501.07172): a measure for choosing the number of anomaly classes, tested on **synthetic** data that resembles EDEN ISS lamp temperatures.
- 📄 [Steinert 2021](https://elib.dlr.de/147565/): a bachelor thesis on a digital twin of the greenhouse that forecasts the sensors 24 hours ahead. The PDF is restricted to DLR.
- [Nordmann 2024](https://elib.dlr.de/207227/1/Master_Thesis_Nordmann.pdf): a master thesis on plant stress detection from EDEN ISS images. I read the abstract and searched the text.
- **Gaps 💡**: quantitative evaluation, root causes, forecasting, and comparison with other facilities.

### Autonomous Greenhouse Challenge
- ✅ Teams controlled the greenhouses with their own algorithms, and in the 4th edition all of them made a profit ([Maree 2025](https://pmc.ncbi.nlm.nih.gov/articles/PMC12299141/)).
- ✅ Simulation and reinforcement learning are active topics, including [a 2026 paper](https://arxiv.org/abs/2607.11959) that uses the 2nd edition's data.
- **Gap 💡**: sensor quality, and generalization across editions.

### NASA OSDR plant studies
- 📄 [Barker 2023](https://doi.org/10.1038/s41526-023-00247-6): a meta-analysis of 15 Arabidopsis spaceflight experiments.
- ✅ [TOAST](https://pmc.ncbi.nlm.nih.gov/articles/PMC7076552/): an interactive database and visualization tool. An "OSDR plant dashboard" has therefore existed since 2020.
- ❓ [GLARE 2025](https://doi.org/10.1038/s41526-025-00525-5): representation learning on spaceflight transcriptomes. I confirmed only the title.
- **Gap 💡**: strict leave-one-study-out evaluation.

### Disease images
- ✅ Training on PlantVillage and testing on PlantDoc gives only 19.7% to 39.9% accuracy ([PlantDoc](https://arxiv.org/abs/1911.10317)).
- ✅ A model that saw only **8 background pixels** reached 49% on PlantVillage ([Noyan](https://arxiv.org/abs/2206.04374)).
- ✅ I found three 2026 papers on bias or cross-dataset performance: [1](https://arxiv.org/abs/2609.20290), [2](https://arxiv.org/abs/2611.00049), [3](https://arxiv.org/abs/2608.20608).
- **Conclusion 💡**: this area is crowded. Avoid it if novelty is the goal.

---

## 4. What you can and cannot do alone 💡

| You can | You cannot | Way around it |
|---|---|---|
| Process all the time series on a free cloud CPU | Test control in a real greenhouse | Use a simulator such as GreenLight, or evaluate offline |
| Inject synthetic faults and measure detection precisely | Confirm that a natural anomaly was a real fault | Report injected faults separately, and call natural ones "candidates" |
| Run pretrained foundation models on a free GPU | Train a large model from scratch | Use zero-shot or light fine-tuning |
| Analyze ready-made OSDR counts tables | Process hundreds of GB of raw sequencing data | Use the processed GeneLab files |
| Give simple engineering explanations | Give reliable biological or agronomic ones | Send specific questions to the EDEN ISS authors; the dataset README has a contact address |

---

## 5. Where a full stack data scientist adds value 💡

- **Pipelines**: put EDEN ISS and AGC into one schema (facility, sensor, unit, time, quality flag) with DuckDB and Parquet. I did not find an existing unified version.
- **EDA and data quality**: short scripts exposed the problems in section 2.1, and I found no paper that documents them.
- **Modeling**: strong baselines and time-based splits without leakage. These matter more than a complex model.
- **Dashboards**: a Streamlit app that shows each sensor's health and the reason for each alert.
- **Deployment**: FastAPI and Docker, replaying the data as if it were live.

---

## 6. Project ideas

Scores are out of 5, and all are my own estimates 💡.

| # | Idea | Novelty | Feasibility | Portfolio | Total |
|---|---|---|---|---|---|
| **1** | **Cross-facility sensor fault benchmark (EDEN ISS + AGC + Spain)** | 4 | 5 | 5 | **14** |
| 2 | Zero-shot forecasting of greenhouse climate with time series foundation models, against simple baselines | 4 | 5 | 4 | 13 |
| 3 | Virtual sensors: predict one sensor from the others as a backup when it fails, with uncertainty | 2 | 5 | 4 | 11 |
| 4 | OSDR: does a flight-versus-ground classifier generalize to an unseen study? | 3 | 3 | 4 | 10 |
| 5 | Disease images under LED light and CEA conditions | 2 | 3 | 3 | 8 |

### The prior-work search I ran

Run on 28 December 2026:

| Source | Query | Result |
|---|---|---|
| arXiv | `"EDEN ISS"` | 1 paper: Rewicki 2024 |
| arXiv | `"autonomous greenhouse challenge"` | 3 papers, none on faults |
| arXiv | `greenhouse AND sensor AND fault` | 3, none across facilities |
| arXiv | `greenhouse AND "anomaly detection"` | 6, none across facilities |
| arXiv | `greenhouse AND "foundation model" AND "time series"` | 0 |
| arXiv | `"controlled environment agriculture" AND "time series"` | 2, including [Lag-Llama for plant water stress](https://arxiv.org/abs/2503.21932) |
| Crossref | Several phrasings on greenhouse sensor faults and anomalies | Closest: [CNN-LSTM-POT 2026](https://doi.org/10.3390/fi18040205) 📄 |
| Web | Three phrasings, one naming EDEN ISS and Wageningen | Closest: the IJPHM paper |

I judged most of these results by title only.

**Conclusions:**

- Injecting synthetic faults into greenhouse data is **not new**. The IJPHM paper built 162 scenarios, and [Zhabko 2026](https://doi.org/10.3390/app16105075) 📄 measured how degraded weather-station data affects forecasting.
- I **found no prior work** that tests across different facilities, or that links a space-analogue greenhouse to ground greenhouses.
- I did not search Scopus, Web of Science or Google Scholar. Do that in week 1.
- For idea 2, foundation models have already been applied to [soil moisture](https://arxiv.org/abs/2610.30971) and [buildings](https://arxiv.org/abs/2604.16443). The new part would be the domain, not the method.

### A small pilot 🔬

I injected three fault types, each lasting 12 hours, into 10 randomly chosen EDEN ISS lamp temperature sensors per fault type. I then compared two simple detectors by AUC:

| Fault | Ridge from the other sensors (mean / worst) | Difference from 24 hours earlier (mean / worst) |
|---|---|---|
| 2°C bias | 0.94 / 0.76 | 0.92 / 0.83 |
| Drift up to 3°C | 0.87 / 0.61 | 0.88 / 0.86 |
| Stuck value | 0.84 / 0.76 | 0.74 / 0.68 |

The task is not already solved, and the more complex method did not always win. This was a quick test on one subsystem with uncleaned data, so do not use the numbers as results.

### Wider competitor search, 29 December 2026

| Work | Read | Threat to idea 1 | Threat to idea 3 |
|---|---|---|---|
| [Lamhour et al. 2026](https://papers.phmsociety.org/index.php/ijphm/article/download/5171/3048) | ✅ Full paper | High: fault injection and repair, but one greenhouse | Low |
| [Shekarian et al. 2024](https://doi.org/10.1016/j.compag.2024.109198) | ❓ Paywalled, known only through the paper above | High until read | High |
| [Munser et al. 2026](https://doi.org/10.1016/j.jprocont.2025.103607) | ❓ Search summary only | Medium: model-based, one small vertical farm | Low |
| [Sensor validation in underground stations, 2026](https://doi.org/10.1016/j.tust.2025.107299) | ❓ Search summary only | Medium: transfers between stations, but for air quality | Low |
| [HVAC fault detection thesis, 2026](https://github.com/hdpatel9206-web/hvac-ahu-dashboard) | README only | Useful precedent: macro-F1 falls from 0.99 to 0.33 in a new building | None |
| [MuViS-C, 2026](https://arxiv.org/abs/2609.18396) | ✅ Main text | Low: tests robustness, not detection, and no agriculture | Very high: ten failure modes on nine datasets |
| [Physics-informed greenhouse reconstruction, 2026](https://arxiv.org/abs/2605.02524) | Parts | Low | Medium: one greenhouse |

I still found no work that tests agricultural sensor fault detection on an unseen facility. Scopus, Web of Science and Google Scholar remain unsearched.

Ideas 2 and 3 will be separate projects in separate repositories. The working plan for idea 1, including its go/no-go gates, is in [project-plan.md](project-plan.md).

---

## 7. Venues and deadlines

All dates in this table come from the official pages ✅

| Venue | Deadline | Fit 💡 |
|---|---|---|
| [IAC 2027](https://www.iafastro.org/assets/files/events/iac/2027/IAC2027_Call_for_papers.pdf), Poznań, session A1.7 Life Support | 400-word abstract: **28 February 2027** (23:59 CET) | **Best fit**, and early results are enough. Budget for travel |
| [ECML PKDD 2027, ADS track](https://ecmlpkdd.org/2027/submissions-ads-track/) | Abstract 5 March, paper **12 March 2027** | Possible but tight |
| [ECML PKDD 2027, Journal Track](https://ecmlpkdd.org/2027/submissions-journal-track/) | 31 January 2027 | Too early |
| [KDD 2027, Datasets & Benchmarks](https://kdd2027.kdd.org/datasets-and-benchmarks-track-call-for-papers/) | Abstract 18 January, paper 25 January 2027 | Right topic, too early. Wait for the next cycle |
| [KDD 2027, ADS](https://kdd2027.kdd.org/applied-data-science-ads-track-call-for-papers/) | Same dates | No: it requires a deployed system, with few exceptions |
| [ICES 2027](https://ices.space/call-for-papers/), St. Louis | Abstracts **closed** on 16 November 2026 | Strong topical fit. Plan for 2028. Student poster abstracts open on 1 February 2027 |

**Journals:** the International Journal of Prognostics and Health Management published the closest paper to this idea, so it is a natural candidate. ❓ I did not confirm its submission rules or timelines.

---

## What I could not confirm

- The competing paper's code on GitHub: I could not reach the repository from my working environment, so check it yourself.
- AGC 1, 2 and 3 files: I read the descriptions, sizes and licenses, but did not download the data.
- The lists of labs and papers reflect what I was able to open. Important groups are certainly missing.
- OSDR counts come from text search, not an official inventory.
