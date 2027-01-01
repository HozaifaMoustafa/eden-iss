# Real fault candidates: labelling rules

30 December 2026. Written before any candidate was plotted or labelled. This is task 2 of the [handover guide](handover.md).

## Why

All faults in the benchmark are injected. This task looks for periods where a real sensor was probably faulty. No facility publishes maintenance records, so a label here is an opinion, not proof.

## Labels

| Label | Use it when |
|---|---|
| Probable fault | The reading is hard to explain by the greenhouse: it freezes while the other reading moves, jumps and comes back at once, or slowly leaves the sensor next to it |
| Probably real | The greenhouse can explain it: day and night, heating, a vent opening, saturated air at 100 % |
| Unclear | Anything else. This is a valid answer |

## How cases are chosen

`scripts/fault_candidates.py` uses three simple searches on the 5-minute data. No detector is used.

- **Frozen:** exactly the same value for at least 6 hours while the other reading (temperature or humidity) moves by at least 1 °C or 5 % RH. Humidity of 99 % or more is skipped.
- **Jump:** a reading at least 4 °C or 15 % RH away from its two-hour median, for no longer than 30 minutes.
- **Leaving its neighbour:** the daily median difference from the other units in the same facility moves at least 2 °C or 10 % RH away from its usual value over the 30 days around it.

At most the strongest case per facility and search enters a batch. One randomly chosen ordinary period per three candidates is mixed in. They check whether a labeller calls everything a fault.

## Rules

- Two people label the same pictures separately. Neither sees the other's answers, the reason a case was chosen, or any detector's output.
- **The answers and the list of reasons stay out of this public repository until both people have finished.**
- Agreement is reported with Cohen's kappa, together with the share of ordinary periods called a fault.
- A case counts as a probable fault only when both people say so.

## Change: an expert is added

1 January 2027. The first labeller had finished and said that they are not an expert. The second had not sent any labels. No labels had been compared with each other or with the list of reasons.

- A person who works with greenhouses or with climate sensors labels the same pictures, under the same rules and without seeing other answers.
- **The expert's label decides.** A case counts as a probable fault when the expert says so. This replaces the last rule above.
- The two earlier sets of labels are kept and reported as labels by non-experts, with Cohen's kappa between each pair of labellers.
- The list of reasons stays closed until all three have finished.
- If no expert is found before the paper is drafted, the original rule applies, and the paper says that no expert was involved.

## Known limits

- The searches find only the kinds of fault they look for, so this cannot measure how common real faults are.
- They resemble some of the rules in the benchmark's `rules` detector, so that detector has an advantage on these cases.
- Values outside the possible range, and periods when the whole EDEN ISS logger froze, were already removed.
- Units in one facility may be controlled differently, so leaving a neighbour can be real.
