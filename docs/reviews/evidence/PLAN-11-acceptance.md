# Plan 11: bounded inquiry and an archive of finished requests — accepted 2026-12-30

| Item | Value |
|---|---|
| Source | 974a407 (programs: 6c6988c) |
| MVS programs | new: OBARCH, OBWAIT (assembler); changed: OBINQ, OBXFR, OBLIST and the jobs around them; new file PENDARC; jobs OBARCH, OBARCIN, OBARCL, OBARCX, OBARCR, OBPENDX, OBPENDR |
| Installed | staging copies a, b, c and the normal MVS |
| Decision | D-034 |

## Criteria
| Criterion | Result |
|---|---|
| Inquiry does not grow with all requests, or has a tested bound and a safe archive | up to 20,000 requests are read, at most 1.66 s; with 30,000 and 60,000 it says so instead of showing totals; 0.33 s after archiving 60,000 (KICKS allows 5 s) |
| Totals, rights, no duplicates, archived lookup, recovery and restart | 77 of 77 checks (volume.py): late use of an archived number, refusals during a day and before OBDONE, three interrupted archive jobs, lost control record |
| Full demonstration | 27 screens as expected at 6c6988c; suite scenarios `main` and `access` at 974a407 |

## Evidence
- Acceptance suite: 34 of 34 at 974a407 (results/acceptance/20261230-175908) and at 6c6988c (20261230-173557).
- Real crashes on copy c, Hercules killed during the pause and right after the job: no request missing, the next archive run puts each in its place. 52 of 52 checks.
- Both runs: plan-11-volume-recovery.txt.

## A fault in our own tools, older than this plan
A job that a crash cut off was reported as OK, because the steps that had run were all RC 0. The missing end message of JES2 is now a failure ("CUT OFF"). Of more than
21,000 stored outputs only the one real crash had been judged wrongly, so no earlier acceptance changes.

## Independent QA
Four rounds: the second passed with findings that led to a simpler design (one job with a pause), the third failed on the fault above, the fourth passed with findings:
docs/qa/plan-11-review.md. Its two low findings (a label, a stricter end message) are fixed in e7da744, which is tested with plan 12.

## .NET readiness
PASS. The batch contract is unchanged; six modern versions pass their 19 cases. To carry over: states, expiry of unused numbers, and that a recorded number can never be
recorded again (tests/online/archive.json, docs/online/STATUS.md). Not to be copied: the archive job with its pause and the bound of 20,000, both limits of this platform.
