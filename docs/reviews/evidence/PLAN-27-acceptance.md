# Plan 27: planted faults — accepted 2026-12-31

**Result: the tests of the bank noticed 2 of 2 private faults, each as predicted by hand; no false alarm on 1 unchanged program.** Two faults show that the way works, not how good the tests are.

| Item | Value |
|---|---|
| New | `scripts/mutate.py`, `scripts/mflib/mutants.py`, `scripts/mflib/detection.py`, `evaluation/blind/mutation/` (method, public controls, targeted checks, instructions of the task) |
| Start / suite / final code | 748f047 / ca2672b / 652cd2e. Between the last two only this tool, its tests, controls and documents changed |
| Where | throwaway copies of the Python version of the bank on this Mac. No change on MVS or staging; no approval for that was needed or used |
| Paid runs | none. The task to find a fault is prepared, not run |
| Tokens | reported by agents: author of the checks 125,427; reviewer 44,271 and 71,589 |

## Criteria
| Criterion | Result |
|---|---|
| Two non-equivalent faults killed, clean control passes, changed files discarded, no test weakened | rounding fault: its targeted check and 1 of 19 existing cases. Posting fault: its targeted check and 3 of 19. No copy left. No existing test, golden master or bank source changed |
| Score and false alarms keep the classes apart | killed, survived, crashed, invalid, harness error, equivalent and control are counted apart; without a clean control there is no score. Public controls provoke five of them: 7 of 7 as wanted |
| Oracle, isolation and teardown verified; no recipe published, no unapproved spend | docs/qa/plan-27-review.md. The reviewer recomputed the checks from the requirements |

## Order
Recipes, then targeted checks by an agent that was told only the two subjects, then predictions by hand, seal and commit (da0f23e), then the first run. The proof of this order is local.

## Evidence
- results/plan27/control.txt and private-run.txt, both at 652cd2e. First private run at ca2672b with the same result.
- Acceptance suite at ca2672b: **53 of 53** (results/acceptance/20261231-231930). At 652cd2e: 238 unit tests, offline check at 194cb69.
- Demonstrations: 3270 with a transfer, 27 screens (results/staging-a/smoke/20261231-234758.txt); .NET bank `webtest.py demo`, pass. Normal MVS healthy, .NET bank of the owner answering; neither was changed.
- .NET-readiness gate: no change of rules, contracts, fixtures or golden masters.

## Independent QA
PASS WITH FINDINGS, all nine closed, among them one of high severity: the date of the changed file gave away the answer of the prepared task. The re-check found three low points; they were fixed afterwards and not reviewed again.

## Limits
- The existing case for interest did not notice the rounding fault; another case did, by its data. The new targeted check covers the exact halves. It has run on the Python version only, not on MVS or the other versions.
- The faults were chosen by the one who knows the tests. One control is a small base for "no false alarm".
- Before a model does the task: approval, the box tested with this folder, one folder per session, a look at the style of the planted lines.

## Show it
`uv run scripts/mutate.py control` (half a minute): K0 clean, K1 killed, K6 survives. The banks: docs/online/PRESENTER.md and modernization/online/DEMO.md.
