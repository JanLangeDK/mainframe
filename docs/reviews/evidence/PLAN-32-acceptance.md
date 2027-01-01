# Plan 32: results and architecture of the blind experiments — accepted 2027-01-01

**Result: one report, [docs/BLIND-MODERNIZATION.md](../../BLIND-MODERNIZATION.md), with a source for every figure; six free checks that anybody with a Mac can repeat without private files.**

| Item | Value |
|---|---|
| New | the report with its diagram, three minutes more in docs/online/PRESENTER.md, a RUNBOOK part for the build |
| Changed | `scripts/build.py`: the control works without private cases, no cases is never a pass, `judge` refuses without private cases |
| Start / suite / corrections | a10f754 / 90d0e63 / 8b7d1b4. After the suite only `build.py` and documents changed |
| Paid runs, MVS changes | none |

## Criteria
| Criterion | Result |
|---|---|
| Every figure traceable, unavailable and invalid named, QA of figures, claims, redaction, links | the reviewer recomputed the figures; all agree. Two cells of the comparison of three banks were wrong, and published with plan 31; corrected, with the date, in evaluation/blind/build/RESULTS.md |
| Public controls repeatable, private procedure described, system demonstrable | six controls from a fresh copy with an empty home folder, no key and no private folder: all exit 0 (results/plan32/outsider/, 90d0e63) |
| One report, diagrams and handoff for the owner; next steps approved apart | the report, its part "Still open", HANDOFF |

## Evidence
- Acceptance suite at 90d0e63: 53 of 53 (results/acceptance/20270101-132839).
- `build.py control` and its unit tests repeated at 8b7d1b4.
- Demonstrations: 3270 with a transfer on copy a, 27 screens (results/plan32/smoke.txt); .NET bank `webtest.py demo`, pass (results/plan32/web.txt). Normal MVS healthy, .NET bank of the owner answering (results/plan32/status.txt).

## Independent QA
docs/qa/plan-32-review.md. Twice "pass with findings": first two medium and eight low ones, then two low ones in one row of the comparison. All corrected; the last two not reviewed again.

## Found on the way
`build.py control` failed for everybody without the private folder, and in a folder called `mainframe`. Nobody had tried it outside this Mac. My first repair let "0 of 0 cases" pass; the repetition on this Mac showed it. The judgement of plan 31 was made before, with 63 and 20 cases.

## Limits
- Repeated as an outsider on the same Mac, not on another one.
- The outline for an article is a local file, not in Git. Publishing it is the owner's decision.
