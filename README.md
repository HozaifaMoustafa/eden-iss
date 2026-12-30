<img src="brand/mark.svg" width="96" alt="A greenhouse with a detector standing at its door">

# Eden ISS (working title)

**If a sensor fault detector is built on some greenhouses, does it still work in a greenhouse it has never seen?**

Greenhouses rely on temperature and humidity sensors, and those sensors fail: they drift, freeze or jump. A new greenhouse has no labeled faults to learn from, so a useful detector has to work there without them. This project measures how well that goes, using public data from five facilities.

- **Stage:** in research, since April 2025. The aim is a scientific paper.
- **Plan:** [docs/project-plan.md](docs/project-plan.md). Its go/no-go gates were written before any result was computed.
- **Joining the project:** [docs/handover.md](docs/handover.md).
- **Early results:** [docs/weeks-1-to-3-results.md](docs/weeks-1-to-3-results.md). The decision to continue is still open.

This is an independent project. It is not part of DLR's EDEN ISS project or of any other facility listed here.

## Data

| Facility | Owner or publisher | Source | Licence |
|---|---|---|---|
| EDEN ISS, Antarctica | German Aerospace Center (DLR). Dataset by F. Rewicki, T. Norman and V. Vrakking | [Zenodo 11485183](https://zenodo.org/records/11485183) | CC BY 4.0 |
| Bleiswijk, Netherlands | Wageningen University & Research. Dataset by S. Maree and others | [4TU.ResearchData](https://data.4tu.nl/datasets/fa102772-32db-4b30-bace-12f2016722ce) | CC BY 4.0 |
| Álava, Navarra and Cartagena, Spain | Commercial growers, not named by the source. Dataset by a team at Universitat Politècnica de València | [Zenodo 21037153](https://doi.org/10.5281/zenodo.21037153), [paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC13718677) | CC BY 4.0 |

The data is downloaded from these sources and is not stored here. The project cleans it, puts it on a 5-minute grid, rounds it and injects artificial faults.

## Run it

Python 3.10 or later. A CPU is enough.

```bash
pip install -e ".[deep,dev]"
python -m pytest
python scripts/build_data.py           # downloads about 165 MB
python scripts/run_benchmark.py        # all detectors, the slowest step
python scripts/report.py               # tables, gates and chart
python scripts/control_same_size.py
```

In the cloud, use [notebooks/weeks_1_to_3.ipynb](notebooks/weeks_1_to_3.ipynb) on Kaggle or Colab.

## Licence

The code is under the [MIT License](LICENSE). The datasets keep their own licences, listed above.

---

<a href="https://hozaifamoustafa.vercel.app"><img src="https://hozaifamoustafa.vercel.app/app/bold-192.png" width="44" alt="Hozaifa Moustafa"></a>

**Made by [Hozaifa Moustafa](https://hozaifamoustafa.vercel.app)** · [LinkedIn](https://www.linkedin.com/in/hozaifamoustafa/) · [GitHub](https://github.com/HozaifaMoustafa)
