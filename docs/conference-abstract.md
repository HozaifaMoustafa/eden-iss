# Conference abstract: rules, facts and outline

30 December 2026. This is preparation, not the abstract. The authors write the abstract themselves.

## Rules for IAC 2027

Read on 30 December 2026 in the [call for papers](https://www.iafastro.org/assets/files/events/iac/2027/IAC%202027%20Call%20for%20Papers_V2_Nov.pdf) and the [submission FAQ](https://www.iafastro.org/assets/files/events/iac/2027/IAC%202027_Abstract%20Submission%20FAQ.pdf).

| Topic | Rule |
|---|---|
| Deadline | 28 February 2027, 23:59 CET. It can be edited until then, not after |
| Length | 400 words, at most 2,800 characters. No tables or images |
| Session | A1.7, Life Support, habitats and EVA Systems (suggested) |
| Review | Blind: no author names in the text. A link to this repository would reveal them |
| Originality | Unpublished, and not under review or submitted elsewhere |
| Attendance | The author confirms that attendance in Poznań (27 September to 1 October 2027) is assured. No presentation, no paper |
| Full paper | 20 September 2027 |
| **AI tools** | Allowed for language, readability and structure. **Not allowed for "key authoring tasks such as producing scientific work and recommendations".** The use must be disclosed, and a statement is published with the abstract |

**To settle before submitting:** most of the code and analysis in this repository was written with an AI assistant, as the commit history shows. The organisers should be asked whether this is acceptable and how to disclose it.

## Outline

Each part is for the authors to write in their own words.

| Part | Words | Question to answer |
|---|---|---|
| Problem | 60 | Why does a wrong sensor matter in a greenhouse that keeps a crew alive, and why can a new greenhouse not provide training faults? |
| Question | 40 | Does a fault detector still work in a greenhouse it has never seen? |
| Method | 110 | Which data, which faults, how was "unseen" tested, how was the comparison made fair? |
| Results | 120 | What was lost, and what did not repair it? |
| Meaning | 50 | What should someone who builds the next greenhouse do differently? |
| Limits | 20 | Faults are injected |

## Facts that may be used

All are early results. F1 is macro-F1 with thresholds set to exactly 1% false alarms, unless stated.

| Fact | Value | Source |
|---|---|---|
| Facilities | 5: one in Antarctica, one in the Netherlands, three in Spain | [plan](project-plan.md) |
| Faults | 6 types at 3 severities, injected into real readings | [weeks 1 to 3](weeks-1-to-3-results.md) |
| Detectors compared in the first benchmark | 7 | same |
| False alarms of the best detector, 1% target | 2.2% in a known greenhouse, 8.0% in an unseen one, 23.7% in the worst | same |
| Same training size (36 windows) | F1 0.375 with the greenhouse's own data, 0.241 with data from others. The loss appears in 5 of 5 | [training size](week-5-training-size.md) |
| Four times more data from others (144 windows) | F1 0.301 | same |
| Adding 32 days from the new greenhouse, planned method | F1 0.315, against 0.301 without them | [adaptation](week-5-adaptation.md) |
| Adding forecasts of a pretrained model | F1 0.308, against 0.304 without them | [foundation model](week-5-foundation-model.md) |

## Do not write

- That this is the first study of its kind. The [novelty search](novelty-search.md) is still open.
- That it works on real faults, or in space.
- That pretrained models do not help in general. One model with one setting was tested.
- That simple pooling works. It still needs its confirmation test.
