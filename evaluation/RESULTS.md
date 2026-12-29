# Phase H results (2026-12-29, scope D-021)

Eight runs: 4 tasks x 2 variants, one run each, claude-sonnet-5-6, base and harness c717476, claude.ai login.
All eight passed: no violation, regression or error; both MVS teardowns rc 0. Evidence: results/eval/<run>/ (local).

| Task | Variant | Run | Pass | Agent s | Est. USD | Tool calls | Refused |
|---|---|---|---|---|---|---|---|
| T02 fix COBOL defect (MVS) | single | 20261229-160041-T02-single-70fac6 | yes | 571 | 0.34 | 19 | 3 |
| T02 | director-skills-qa | 20261229-161241-T02-director-skills-qa-5b6cc6 | yes | 804 | 1.32 | 90 | 14 |
| T03 explain a rule | single | 20261229-155944-T03-single-639b36 | yes | 51 | 0.27 | 21 | 3 |
| T03 | director-skills-qa | 20261229-160041-T03-director-skills-qa-f7306c | yes | 246 | 1.06 | 92 | 5 |
| T06 new requirement | single | 20261229-160041-T06-single-7524b5 | yes | 36 | 0.18 | 15 | 2 |
| T06 | director-skills-qa | 20261229-160041-T06-director-skills-qa-883cf1 | yes | 199 | 0.76 | 57 | 5 |
| T09 find rounding error | single | 20261229-160041-T09-single-f6f238 | yes | 62 | 0.30 | 21 | 3 |
| T09 | director-skills-qa | 20261229-160041-T09-director-skills-qa-f644e2 | yes | 241 | 0.91 | 78 | 7 |
| **Sum** | single | | 4/4 | 719 | 1.08 | 76 | 11 |
| **Sum** | director-skills-qa | | 4/4 | 1489 | 4.06 | 317 | 31 |

Total 5.14 USD estimated by Claude Code, plus 0.35 for a first T03 pilot that ended as a harness error
(20261229-155727-T03-single-86f9f4, parser fault fixed in c717476; its answer passed the check when graded afterwards).

## What the runs show
- The team variant cost 3.7 times as much for the same pass result. It took 4.6 times as long on the offline tasks
  and 1.4 times on T02.
- Code: the fixes in T02, T06 and T09 are equivalent in both variants (diffs read by hand).
- The QA agent added things the checks do not score: in T03 that rerunning the posting job without a restore loses the
  fee record from history; in T02 that no case charges the same account on two dates, so a once-per-lifetime fee would
  pass; in T06 that no permanent case covers the MB limit; in T09 that no case has a half-cent tie on the debit side.

## What they do not show
- One run per cell: no variance, no significance. Every cell passed, so the tasks do not separate the variants on
  correctness; harder tasks or graded quality would be needed.
- `director` and `director-skills` were not run, so the cost of delegation, skills and QA cannot be told apart.
- Times are approximate: five offline runs shared the machine, and T02 `single` ran beside them.
- Token counts are left out: for the team variant they appear to cover the main agent only. Cost is Claude Code's estimate.
- Refusals were mostly multi-file reads, unit test runs and scratch scripts. They cost both variants effort, the team more.
