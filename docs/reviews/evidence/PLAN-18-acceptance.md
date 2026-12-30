# Plan 18: confined runs for the independent reviewer — accepted 2026-12-30

| Item | Value |
|---|---|
| Source | 6b8d124 |
| New | scripts/qarun.py; rewritten: .claude/hooks/qa_bash_guard.py |
| Installed | nothing on MVS |
| Decision | D-039 |

## Criteria
| Criterion | Result |
|---|---|
| QA works on a clean snapshot, evidence apart, source changes refused or detected | confined runs at 6b8d124: `offline`, `modern csharp-semantic` and `online demo` (34 of 34), all PASS; tests/unit/test_qarun.py tries to write, connect, signal and start jobs |
| No claim of complete isolation; demonstration and suite pass | RUNBOOK, Independent QA, lists what is not covered; results above |

## Evidence
- Plans 14 to 18 were tested together at 6b8d124: acceptance suite 39 of 39 (results/acceptance/20261230-203609), all nine recovery scenarios 117 of 117 checks, demonstration 27 screens as expected.
- No golden master changed.
- The runner proves its sandbox before every run and refuses to run without it.

## Independent QA
docs/qa/plan-17-18-review.md. The reviewer failed the first versions of the command guard and found each way around it; all are fixed and are test cases now. Final verdict: passed with findings (LOW).
Open: git and the plain reading commands have no allow list of options; the first QA session after the merge should confirm that the installed guard refuses a forbidden command; a check can read what the Mac user can read; a program on a staging MVS could give commands to its own Hercules (not tried).

## .NET readiness
PASS. No rule, contract or fixture change. This is the accepted baseline for the decision about plan 19, which needs the owner's approval.
