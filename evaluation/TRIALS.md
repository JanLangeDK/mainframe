# Next batch of trials (plan 23), prepared and not approved

No run of this list may start without the owner's approval of model, runs and largest cost.

| Item | Value |
|---|---|
| Question | Do delegation, skills and an independent QA give better engineering on harder tasks, and at what cost? The first batch could not tell: every run passed (RESULTS.md) |
| Tasks | T11, T12. No MVS, so nothing on the mainframe is touched |
| Variants | single, director, director-skills, director-skills-qa: each adds one thing to the one before |
| Model | claude-sonnet-5-6, the same as in the first batch |
| Runs | 2 tasks x 4 variants x 1 = 8, one after the other |
| Largest cost | 5 USD per run (Claude Code stops there) = 40 USD |
| Expected cost | 10 to 20 USD. A guess: the first batch took 0.18 to 1.32 USD per run on easier tasks |
| Base | the accepted commit of plan 22, given with `--base` |
| Grading | blind, by a reader who has not seen the runs |

A run that ends for a reason outside the agent (login, API) is reported and may be repeated once inside the same limit. One run per cell shows no variance: a difference of one or two hidden cases means nothing.
After the batch: both demonstrations are run again, results go to RESULTS.md.
