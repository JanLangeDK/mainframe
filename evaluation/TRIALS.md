# Batch of trials of plan 23: approved and done on 2026-12-31

The owner approved these six runs, at most 30 USD. All six were made, none was repeated; results: RESULTS.md. A further batch needs a new approval of model, runs and largest cost.

| Item | Value |
|---|---|
| Question | Do delegation and an independent QA give better engineering on harder tasks, and at what cost? The first batch could not tell: every run passed (RESULTS.md) |
| Tasks | T11, T12. No MVS, so nothing on the mainframe is touched |
| Variants | single, director, director-qa: each adds one thing to the one before. No skills: the project's skills are about MVS and do not fit these tasks, so a run with them would say nothing |
| Model | claude-sonnet-5-6, the same as in the first batch |
| Runs | 2 tasks x 3 variants x 1 = 6, one after the other: T11 single, director, director-qa, then T12 the same |
| Largest cost | 5 USD per run (Claude Code stops there) = 30 USD |
| Expected cost | 8 to 18 USD. A guess: the first batch took 0.18 to 1.32 USD per run on easier tasks |
| Base | frozen in `task.json` of both tasks |
| Grading | blind, by an agent that has not seen the runs, inside the normal subscription session (not in the figures above) |

A run that ends for a reason outside the agent (login, API) is reported and may be repeated once inside the same limit. One run per cell shows no variance: a difference of one or two hidden cases means nothing.
After the batch: both demonstrations are run again, results go to RESULTS.md.
