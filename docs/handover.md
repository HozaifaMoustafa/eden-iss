# Handover guide

For anyone who joins the project. Start here, then read the [project plan](project-plan.md).

## The project in one minute

A sensor fault detector is trained on four greenhouse facilities and tested on a fifth that it has never seen. Real sensor readings come from public data. The faults are injected, so the right answers are known.

What the early results say so far:

1. A detector loses accuracy in an unseen greenhouse, even with the same amount of training data ([training size](week-5-training-size.md)).
2. Four times more data from other greenhouses gives back less than half of the loss.
3. A month of data from the new greenhouse is not enough either ([adaptation](week-5-adaptation.md)).
4. A pretrained forecasting model did not help in a useful way ([foundation model](week-5-foundation-model.md)).

**The largest weakness:** all faults are injected. No result has been checked on real faults yet.

## Working rules

- **Write the design and the pass rules before running an experiment,** in `docs/`, and commit them. Results go below the design. The design is not edited afterwards.
- **Report failures as they are.** A comparison that was added after seeing the results is labelled as such.
- **Never tune anything on the test windows.**
- **Every number needs its source file and commit.** Results are called "early result" until the week 4 decision is made.
- **Do not write that this is the first study of its kind.** The [novelty search](novelty-search.md) is not closed.
- **The repository is public.** No private data, emails or personal details, and no data that someone shared in confidence.
- One task, one branch, one pull request. The tests and `ruff check .` pass before a merge into `main`.
- When a task is finished, update `PORTFOLIO.md`.

## Set up

A computer is not required: Kaggle or Colab is enough. Weeks 1 to 3 are in [this notebook](../notebooks/weeks_1_to_3.ipynb). The commands below continue from it, in the same session.

```bash
python scripts/training_size.py          # about 30 minutes on 4 cores
python scripts/report_training_size.py
python scripts/adaptation.py             # about 40 minutes on 4 cores
python scripts/report_adaptation.py
```

The foundation model experiment also needs `pip install -e ".[foundation]"` and the Chronos-2 weights: `config.json` and `model.safetensors` from `https://autogluon.s3.amazonaws.com/chronos-2/`, in one folder.

```bash
python scripts/forecast.py FOLDER        # slow on a CPU; uses a GPU if there is one; can be resumed
python scripts/foundation.py
python scripts/report_foundation.py
```

## Tasks

### 1. Reproduce the results

Run everything from a new session and compare with the files in `results/`.

**Done when:** a short note lists each file as identical or different, with the largest difference. A difference is a finding, not a failure.

### 2. Find real faults

Look for periods in the five datasets where a sensor was probably faulty: frozen values, slow drift against a neighbouring sensor, impossible jumps. The cleaning step removes some of them, so start from the raw files and `src/ceafaults/ingest.py`.

- Write down what counts as a fault before looking.
- Two people label the same periods separately, without seeing any detector's output. Then compare.
- Keep three labels: probable fault, probably real, unclear. Without maintenance records, none of them is certain.

**Done when:** there is a table of candidates with facility, sensor, dates, reason and both labels, and the detectors have been scored on it.

### 3. Confirm that simple pooling helps

Adding the new days to the training data with equal weight looked better than the planned method, but this was seen after the run. It needs a test on windows that have not been used. Test periods were capped at 40 windows, so EDEN ISS has 62 unused ones, Álava 22 and Navarra 40. Bleiswijk and Cartagena have none left.

**Done when:** a design was committed first, and the result is reported whichever way it goes.

### 4. Conference abstract

The plan targets IAC 2027, with abstracts due on 28 February 2027. Check the date and the format on the official site before writing.

**Done when:** a complete draft exists at least three weeks before the deadline, using only results that are in `results/`.

## Open questions

- Is the idea new? One paywalled paper still has to be read in full. Its author has been asked for a copy.
- Can data with real sensor replacements be obtained? One research group has been asked.
- Why does Cartagena keep a high false alarm rate even after adaptation?
