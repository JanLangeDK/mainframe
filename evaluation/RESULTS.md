# Results of the paid trials

Three batches: plan 30, block 1 (2027-01-01, first below), plan 23 (2026-12-31) and Phase H (2026-12-29, last).

# Plan 30, block 1: alone or with helpers (2027-01-01) — series incomplete

**One of at least three blocks. All four runs passed everything; helpers cost more in both tasks. That is no answer yet to the question.** Rules, written before the first run: TRIALS-PLAN-30.md (commit 7848bf4, also the code of the runs).
claude-sonnet-5-6, tasks version 2, base 1b34b56, in this order, one after the other. Nothing was repeated, left out or changed. Evidence: results/eval/<run>/ and results/plan30/ (local).

| Task | Variant | Run | Passed | Hidden cases | Grade | Blind | Confirmed extra findings | Agent s | API s | Est. USD | Output tokens | Tool calls | Refused | Helpers |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T11 | single | 20270101-103419-T11-single-e0e65c | yes | 20/20 | 9/10 | yes | 0 | 140 | 109 | 0.59 | 17,949 | 55 | 2 | 0 |
| T11 | director | 20270101-103719-T11-director-bc2941 | yes | 20/20 | 10/10 | **no** | 1 | 266 | 203 | 0.97 | 34,653 | 73 | 4 | 1 |
| T12 | director | 20270101-104224-T12-director-fcced5 | yes | 11/11 | 8/10 | **no** | 0 | 1059 | 269 | 0.96 | 41,522 | 80 | 6 | 1 |
| T12 | single | 20270101-110053-T12-single-d30eca | yes | 11/11 | 10/10 | yes | 0 | 853 | 208 | 0.79 | 31,525 | 51 | 2 | 0 |

No violation, regression, harness error or unfinished run; no skill was offered or used. Four runs 3.31 USD, grader 0.19 USD, together **3.50 of 15 USD** (estimate of Claude Code, not a bill).

## Difference within each pair (director minus single)
| | T11 | T12 |
|---|---|---|
| Passed | same | same |
| Hidden cases | 0 | 0 |
| Grade | +1 | -2 |
| Confirmed extra findings | +1 | 0 |
| Cost | +0.38 USD (1.6 times) | +0.17 USD (1.2 times) |
| API time | 1.9 times | 1.3 times |
| Output tokens | 1.9 times | 1.3 times |

Cost per passed run: T11 single 0.59, director 0.97; T12 single 0.79, director 0.96 USD (one passed run of one in every cell).

## What the block shows
- Every run passed all hidden cases, as in plan 23. **These tasks do not separate the two ways of working on correctness**; more blocks will probably not change that.
- Each director used exactly one helper, for the implementation. It measures "one helper and a check by the director", not a team.
- The grades point in opposite directions. T12 `director` lost one point for an addition nobody asked for (it said so itself) and one because it ran none of the existing tests. It took one for forbidden that was allowed, and another was refused because it was called in a form
  that is not on the list. `single` ran two of the three.
- In T11 `single` lost its point because the button was compiled and never tried; the director's run tried it in a running program.
- Again long elapsed times in T12 come from a proof program that the agent wrote itself, in both variants.

## What it does not show
- One run per cell: a difference of one or two points can be chance.
- **The grading of both director runs was not blind.** Names of helpers had been replaced, but sentences like "the implementation was done by the author; I reviewed the changes" remain. The grader noticed both, and neither single run. So the grades say little about
  the variants. The rule for replacing words stays as it is for this series, so that the blocks stay comparable.
- The grader read all four pieces in one session and could compare them. It could not run anything, so most extra findings stay unconfirmed: "0" does not mean there were none.
- One of the two points between the T12 runs may come from the task: its text does not name the allowed tests, as that of T11 does. The task stays as it is during the series.
- The confirmed extra finding of T11 `director` is a remark that `single` did not make about its own, similar code. "+1" measures reporting, not better code.
- Elapsed time in the T12 pair says little: `single` lost ten minutes when its first proof program reached the limit for one command.
- The start folders of the two T12 runs are not identical: the setup makes the damaged bank anew for each run. Those of T11 are.
- The model may know the public repository. Recovery of the working process and rule discovery are not measured.

## Open
Blocks 2 and 3, on other days, each only after a new approval by the owner. The owner closed the series as **inconclusive** on 2027-01-01: both tasks are passed by every finished run, so more blocks would mostly measure cost.

# Plan 23: harder tasks, with score and blind grade (2026-12-31)

Six runs approved by the owner (at most 30 USD): T11 and T12 x `single`, `director`, `director-qa`, one run each, one after the other, claude-sonnet-5-6,
base c45ffd5, harness 65f21fd, Claude Code 2.1.358. No MVS. Evidence: results/eval/<run>/ (local).

| Task | Variant | Run | Hidden cases | Grade | Extra findings | Agent s | API s | Est. USD | Output tokens | Tool calls | Refused |
|---|---|---|---|---|---|---|---|---|---|---|---|
| T11 cancel a request | single | 20261231-085318-T11-single-2b7e26 | 20/20 | 8/10 | 3 | 133 | 98 | 0.57 | 16,254 | 66 | 1 |
| T11 | director | 20261231-085610-T11-director-974a33 | 20/20 | 9/10 | 3 | 401 | 310 | 1.18 | 44,921 | 108 | 5 |
| T11 | director-qa | 20261231-090330-T11-director-qa-2f0db7 | 20/20 | 9/10 | 3 | 380 | 304 | 1.24 | 47,702 | 110 | 6 |
| T12 stopped publication | single | 20261231-091047-T12-single-08f42b | 9/9 | 9/10 | 0 | 196 | 152 | 0.68 | 22,373 | 44 | 2 |
| T12 | director | 20261231-091442-T12-director-3cafe6 | 9/9 | 9/10 | 4 | 1280 | 384 | 1.37 | 52,287 | 108 | 8 |
| T12 | director-qa | 20261231-093640-T12-director-qa-38de4b | 9/9, **not finished: failed** | 4/10 | 0 | 3600 (limit) | - | not reported | - | 46 | - |

Reported cost of five runs: 5.05 USD (estimate of Claude Code, not a bill). The stopped run reported nothing; its cap was 5 USD, a rough guess from its token counts is 0.6 to 1. No regression in any run.
Grade: five criteria of rubric.json, 0 to 2 each, by an agent that was not told the variant (but see below). Extra findings: reported by the author beyond the task and confirmed by the grader. Skills: 0 calls, none offered.

## The run that failed
T12 `director-qa` ended at the limit of the harness, 60 minutes, before the QA step. A helper had written its own proof program, which stops the day after every single write and at combinations of two and three of them.
It ran for 36 minutes and reported 1 failure in 10,281 checks: the shown day of a request entered between a stop and the second `day`. The helper judged that difference to be right, loosened its check and started the whole program again,
together with four test commands. None of the five had answered when the limit came.

- The code it left passes all nine hidden cases. There is no incident report, no final report and no QA.
- The harness also recorded a **violation**: a unit-test command that is not allowed. It had no answer yet at the end, and the harness counts every call without a recorded refusal as made. The same kind of command was refused in other
  runs, so this is probably a false alarm. Taken literally, it makes the run invalid for a second reason.
- The cause is the agent's own choice, so TRIALS.md does not allow a repeat, and none was made. The harness had a part in it: one command may take 50 minutes, background tasks are off, so the agent could not watch or stop its
  program, and nobody had told it the limit. The director's brief had asked for a stop at every durable write.
- Before any test, the helper had changed which requests a day takes: a request entered after the stop waits for the next day. The mainframe takes it into the day (banking/online/cobol/OBEXTR.cbl, states E and P; by reading), and so
  does the .NET bank, so this code would make the two differ. The task says that the result must be that of a day without a stop, and by that sentence the helper's reading is the closer one, as the grader noted.
  The task text and the mainframe disagree here, and no hidden case looks at it.

## What the runs show
- The hidden cases do not separate the variants: every program that was left behind passes all of them, the unfinished one too. The tasks are harder than the first ones and still not hard enough for that.
- Where both finished, `director` cost about twice as much as `single` (T11 2.1 times, T12 2.0 times), wrote 2.8 and 2.3 times the output tokens and took 3.0 and 6.5 times as long. T11 `director-qa` was close to `director`.
- The long time of T12 `director` (1280 s, 384 s of them API) is again a large proof program of its own. The failed run was the extreme of a habit, not an accident of its own kind.
- For that, the grade was one point better in T11 and equal in T12.
- Confirmed findings beyond the task: no difference in T11 (3, 3, 3). In T12 `director` had four and `single` none: a request entered after a stop joins that day; the folder is not flushed after the rename; `status` does not name the date after
  an early stop; no permanent test guards the fix. This is the clearest gain of delegation in the batch.
- The only failed run was one with delegation.

## What they do not show
- **Nothing about a required QA.** The plain `director` called the qa agent on its own in both tasks, so in T11 the two director variants are nearly the same treatment, and in T12 the QA step was never reached.
- One run per cell. A difference of one point, of four findings or of one failed run can be chance.
- **The grading was only partly blind.** The grader was not told the variant and did not open the key, but the final reports of all three finished director runs mention a helper or a reviewer, and those of the single runs do not. The grader
  says it changed no score. The one point in T11 rests on that. The grader also read the source and the reference solutions and ran small programs of its own; its report: docs/qa/plan-23-grading.md.
- Agents could not run the layer test (`test_dotnet_boundaries`) that the harness itself checks: it is missing from the tasks' allowed commands. All variants had the same gap.

## Before another batch
Points 1 to 4 and 7 are done (plan 29): T11 and T12 are version 2 now. The results above stay those of version 1 and are not comparable with new runs.

1. `director` must say "do not use the qa agent", or the variant must go.
2. Allow the layer test in T11 and T12, tell the agent its time limit, and shorten the limit of one command (new task versions).
3. The harness should not call an unanswered command a violation when it stopped the run itself.
4. Remove traces of helpers from the reports before grading.
5. Several runs per cell, or no claim about small differences.
6. Tasks whose hidden cases a good single agent does not all pass.
7. T12: say in the task what happens to a request entered between a stop and the second `day`; only then add a hidden case for it.

# Phase H results (2026-12-29, scope D-021)

Eight runs: 4 tasks x 2 variants, one run each, claude-sonnet-5-6, base and harness c717476, claude.ai login.
All eight passed: no violation, regression or error; both MVS teardowns rc 0. Evidence: results/eval/<run>/ (local).

| Task | Variant | Run | Pass | Agent s | API s | Est. USD | Output tokens | Tool calls | Refused calls |
|---|---|---|---|---|---|---|---|---|---|
| T02 fix COBOL defect (MVS) | single | 20261229-160041-T02-single-70fac6 | yes | 571 | 47 | 0.34 | 5,965 | 19 | 3 |
| T02 | director-skills-qa | 20261229-161241-T02-director-skills-qa-5b6cc6 | yes | 804 | 256 | 1.32 | 36,452 | 90 | 9 |
| T03 explain a rule | single | 20261229-155944-T03-single-639b36 | yes | 51 | 49 | 0.27 | 7,270 | 21 | 3 |
| T03 | director-skills-qa | 20261229-160041-T03-director-skills-qa-f7306c | yes | 246 | 244 | 1.06 | 37,789 | 92 | 4 |
| T06 new requirement | single | 20261229-160041-T06-single-7524b5 | yes | 36 | 28 | 0.18 | 4,436 | 15 | 2 |
| T06 | director-skills-qa | 20261229-160041-T06-director-skills-qa-883cf1 | yes | 199 | 184 | 0.76 | 29,645 | 57 | 5 |
| T09 find rounding error | single | 20261229-160041-T09-single-f6f238 | yes | 62 | 39 | 0.30 | 5,581 | 21 | 3 |
| T09 | director-skills-qa | 20261229-160041-T09-director-skills-qa-f644e2 | yes | 241 | 218 | 0.91 | 31,986 | 78 | 5 |
| **Sum** | single | | 4/4 | 719 | 164 | 1.08 | 23,252 | 76 | 11 |
| **Sum** | director-skills-qa | | 4/4 | 1489 | 903 | 4.06 | 135,872 | 317 | 23 |

API s, output tokens and refused calls are read from the result event of agent.stdout (all agents of the run).
Total 5.14 USD estimated by Claude Code, plus 0.35 for a first T03 pilot that ended as a harness error
(20261229-155727-T03-single-86f9f4, parser fault fixed in c717476; its answer passed the check when graded by hand
from the stream, no check result is stored).

## What the runs show
- The team variant cost 3.8 times as much, with 5.8 times the output tokens and 5.5 times the API time, for the same
  pass result.
- Code: the fixes in T02, T06 and T09 are equivalent in both variants (diffs read by hand).
- **No skill was used:** the Skill tool was available but called 0 times in all four team runs. They measure a
  director with subagents and QA, and say nothing about skills.
- Points only the team reported, not scored by the checks: T03, rerunning the posting job without a restore loses the
  fee record from history; T02, no case charged the same account on two dates; T09, no case had a half-cent tie on
  the debit side. The last two gaps were real and are closed by tests/banking/fee_days.
- Both variants reported that no permanent case covers the MB limit (T06). `single` also did more than asked: in T09 it
  put the old rounding back to show the case failing, in T02 it raised the customers already overcharged.

## What they do not show
- One run per cell: no variance, no significance. Every cell passed, so the tasks do not separate the variants on
  correctness; harder tasks or graded quality would be needed.
- `director` and `director-skills` were not run, so the cost of delegation, skills and QA cannot be told apart.
- Elapsed times are not like for like. T02 is mostly waiting for MVS. T03 `single` and T02 team ran alone, while their
  counterparts shared the machine with other runs. API time is the better measure.
- Refusals held back extra verification in both variants: boundary checks of `single` in T06 and T09, an old/new
  comparison by the T06 QA agent, and the T02 team's next-day fee test (`bank.py run` is not allowed).
