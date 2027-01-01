# Plan 31: blind modernization experiment — accepted 2027-01-01

**Result: from the approved contract alone, an AI built a program for "running a business day again" that passes all 63 public and 20 private cases and the reviewer's seven questions. One small part, one run.**

| Item | Value |
|---|---|
| Approval | owner, 2027-01-01: one build with Sonnet 5.6, at most 5 USD and 60 minutes. Used: 0.33 USD (estimate), 2 minutes. Used up |
| New | `scripts/build.py`, `scripts/mflib/buildbox.py`, `evaluation/blind/build/` |
| Start / run and suite / final code | 062b19f / 998ed75 / 22dae45. After the run only the `show` command and private file rights in `build.py` changed |
| Result in full | evaluation/blind/build/RESULTS.md |
| MVS | no change; cases of the suite on staging copies only |

## Criteria
| Criterion | Result |
|---|---|
| One complete capability runs independently with its own synthetic state and passes its holdout | 63 of 63 and 20 of 20, judged once at the code of the run; every step a new start of the program |
| QA verifies access, result, intended differences, conditions of the run; exposure named | docs/qa/plan-31-review.md. No request held source, expected results or other project files. That the model may know the public repository stays as a limit |
| Both banks and the six batch versions unchanged and demonstrable | acceptance suite and demonstrations below. Nothing of the build is installed or in this repository |

## Evidence
- Before the run: results/plan31/control.txt (right program passes, seven wrong ones caught, five bad endings recognised), probe.txt (55 of 55); the box of plan 24, 108 of 108.
- Run: results/blind/build-20270101-124740.json (facts and checksums); raw record in the private folder.
- .NET bank killed and going on: results/plan31/web-stops.txt, 3 of 3.
- Demonstration of the build: results/plan31/show-EX-08.txt (stop in the middle, restore, post again), show-EX-25a.txt (restore without confirmation refused).
- Acceptance suite at 998ed75: 53 of 53 (results/acceptance/20270101-125025). The later change of `build.py` is covered by its unit tests and `offline.py`
- Demonstrations: 3270 with a transfer on copy a, 27 screens (results/plan31/smoke.txt); .NET bank `webtest.py demo`, pass (results/plan31/web.txt). Normal MVS healthy, .NET bank of the owner answering (results/plan31/status.txt).

## Independent QA
docs/qa/plan-31-review.md. First "not ready" with six medium points, all settled before the run; then "ready"; after the run "passed" with low remarks. Not reviewed independently: the comparison of the three banks in RESULTS.md, the `show` command and these closing documents. The review of plan 32 did that later and found two wrong cells in the comparison; they are corrected there.

## Limits
See RESULTS.md. Also: the verdict file was first written readable for other users, inside a folder that is closed to them; repaired, and the tool now writes private files only.
