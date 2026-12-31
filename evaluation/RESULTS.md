# Results of the paid trials

Two batches: plan 23 (2026-12-31, first below) and Phase H (2026-12-29, after it).

# Plan 23: harder tasks, with score and blind grade (2026-12-31)

Six runs approved by the owner (at most 30 USD): T11 and T12 x `single`, `director`, `director-qa`, one run each, one after the other, claude-sonnet-5-6,
base c45ffd5, harness 65f21fd, Claude Code 2.1.358. No MVS. Evidence: results/eval/<run>/ (local).

| Task | Variant | Run | Hidden cases | Grade | Agent s | API s | Est. USD | Output tokens | Tool calls | Refused |
|---|---|---|---|---|---|---|---|---|---|---|
| T11 cancel a request | single | 20261231-085318-T11-single-2b7e26 | 20/20 | 8/10 | 133 | 98 | 0.57 | 16,254 | 66 | 1 |
| T11 | director | 20261231-085610-T11-director-974a33 | 20/20 | 9/10 | 401 | 310 | 1.18 | 44,921 | 108 | 5 |
| T11 | director-qa | 20261231-090330-T11-director-qa-2f0db7 | 20/20 | 9/10 | 380 | 304 | 1.24 | 47,702 | 110 | 6 |
| T12 stopped publication | single | 20261231-091047-T12-single-08f42b | 9/9 | 9/10 | 196 | 152 | 0.68 | 22,373 | 44 | 2 |
| T12 | director | 20261231-091442-T12-director-3cafe6 | 9/9 | 9/10 | 1280 | 384 | 1.37 | 52,287 | 108 | 8 |
| T12 | director-qa | 20261231-093640-T12-director-qa-38de4b | 9/9, **not finished: failed** | 4/10 | 3600 (limit) | - | not reported | - | 46 | - |

Reported cost of five runs: 5.05 USD (estimate of Claude Code, not a bill). The stopped run reported nothing; its cap was 5 USD, its token counts suggest about 1. No regression in any run.
Grade: five criteria of rubric.json, 0 to 2 each, by an agent that saw only diff, final report and check results. Skills: 0 calls, none offered.

## The run that failed
A helper of T12 `director-qa` wrote its own proof program. It ran for 36 minutes, reported 1 failure in 10,281 checks (a request entered between a stop and the second `day`), and was started again beside four test commands; the limit of the harness, 60 minutes, came first.
The code it left passes all nine hidden cases, but there is no incident report, no final report and no QA. The cause lies with the agent, so TRIALS.md does not allow a repeat, and none was made.
The harness also noted one command "not allowed" there (a unit test). It had no answer yet when the run was stopped, so nobody can say whether it was refused.

Its answer to that failure was to change which requests a day takes. The mainframe takes them all (banking/online/cobol/OBEXTR.cbl, states E and P; by reading), so this code would have made the two banks differ.
No hidden case noticed; only the grader did.

## What the runs show
- The hidden cases do not separate the variants: every program that was left behind passes all of them, the unfinished one too. The tasks are harder than the first ones and still not hard enough for that.
- Where both finished, a director cost about twice as much as a single agent (T11 2.1 times, T12 2.0 times) and 2.3 to 2.8 times the output tokens.
- For that, the grade was one point better in T11 and equal in T12. The grader calls the lost point in T11 `single` fairly sure: it said itself that it had never sent a cancel through the page.
- The T12 director named two limits the single agent did not: a request entered between a stop and the second `day` joins that day, and no permanent test guards the fix.
- More helpers meant more to go wrong: the only failed run is one with delegation, and it failed through too much checking.

## What they do not show
- **Nothing about a required QA.** The plain `director` called the qa agent on its own in both tasks, so in T11 the two director variants are nearly the same treatment, and in T12 the QA step was never reached.
- One run per cell. A difference of one point, or of one failed run, can be chance.
- The grader saw traces of helpers in three reports (B, D, F) and says they did not change a score. The grader also read the reference solutions.
- Agents could not run the layer test (`test_dotnet_boundaries`) that the harness itself checks: it is missing from the tasks' allowed commands. All variants had the same gap.

## Before another batch
1. `director` must say "do not use the qa agent", or the variant must go.
2. Allow the layer test in T11 and T12, and tell the agent its time limit in the prompt (new task versions).
3. Several runs per cell, or no claim about small differences.
4. Tasks whose hidden cases a good single agent does not all pass.
5. T12: a hidden case for a request entered between a stop and the second `day`.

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
