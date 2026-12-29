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
