# What a way of working costs: the rules of counting

Improvement plan 39. `frozen.json` holds the checksums. **This is a calculation, not an experiment. No saving, return or advantage over people is claimed anywhere: there is no measured baseline for it.**

## Units
| Category | Unit |
|---|---|
| discovery, preparation, orchestration, implementation, review, rework, infrastructure | USD |
| people: time in which a person actively worked | minutes, never turned into money in a report |
| elapsed: from start to end, waiting included | minutes, never added to the time of people |

## Rules
1. Every run that was started counts with its cost, also when it was wrong, stopped or invalid. Cost per right run = all known cost of the arm / right runs; no right run, no number.
2. An amount is a number or `unavailable`. Unavailable and not recorded are never zero; a real zero is written down as 0.
3. A sum is called total only when every category of every run has an amount. Otherwise it is a **known part**, with the list of what is missing.
4. What was made once for several runs is one event for all of them, split equally. What is inside another event is marked `part_of` and not added again.
5. Two equal amounts of one category for the same runs from the same source are refused as one cost entered twice. If they are two, the source has to say so.
6. Every amount says whether it was measured, estimated, judged or simulated, and where it comes from. Costs of model runs are estimates of the client, not bills.
7. Two arms are compared as a whole only with the same tasks, equally many runs and complete costs. Otherwise known parts may stand side by side, with that said.
8. What was made once is listed with its full cost apart; how many uses it is spread over is an assumption and belongs to a scenario.
9. Time that got free is not money saved.

## Scenarios
`scenarios.json` holds invented numbers and says so. They show when a one-off effort would be earned back if an hour of a person had a given value. None is a wage or a price.

## Recorded runs
`measured/` holds the ten runs of plans 23 and 30 from `evaluation/RESULTS.md`, all with their published, estimated cost. One stopped run reported nothing. The cost is that of the whole session: orchestration by a director can not be told apart and is listed as missing. People, preparation,
discovery and infrastructure were never recorded. The grading of plan 23 has no published cost. Plan 23 used version 1 of the two tasks and plan 30 version 2: `evaluation/RESULTS.md` calls them not comparable with each other, so a sum over both describes what was spent and no more.
The published sum of plan 23 is 5.05 USD; the rounded rows give 5.04. The third batch there (Phase H, other tasks and another way of running) is left out.

## Limits
- Equal split of shared effort is a convention.
- A run that is missing from both lists is not noticed; nor is one cost entered twice with different sources.
- The rules may be changed at any time, because no result depends on them; `frozen.json` only shows that they were.
- The two tasks are programming tasks. They say nothing about the cost of a whole process.
- No event of plans 33 to 38 exists: none of them was run with a model.
