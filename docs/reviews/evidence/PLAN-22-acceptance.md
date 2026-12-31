# Plan 22: harder evaluation tasks and scores — accepted 2026-12-31

| Item | Value |
|---|---|
| New | tasks T11 and T12 (hidden cases), rubric, blind grading, count of skill calls, variant director-qa, evaluation/TRIALS.md |
| Decision | D-043 |
| Paid runs | none |

## Criteria
| Criterion | Result |
|---|---|
| Negative control fails, reference passes; rubric and variants versioned and ready | eleven tasks validated on 2026-12-31 (T01, T02, T05 on a staging copy), T10 retired; `probe` refuses or flags every attack; T11 and T12 frozen on c45ffd5 |
| Skill use measured; demonstrations unaffected | calls of the Skill tool counted by name; results above |

## Evidence
- Bank code tested: 410048a. Acceptance suite 53 of 53 (results/acceptance/20261231-010236): MVS suites on the staging copies, six batch versions 19 of 19 each, the .NET bank through its use cases and through its pages (194 steps each), its web tests, unit tests, analysis check.
- After it only evaluation tools, the QA command guard, documents and one new command (`bank.py compress`, tried on staging copy c) changed; unit tests, offline checks and web tests were repeated at the final commit.
- Release manifest docs/releases/2026-12-31-dotnet-bank.json. No golden master changed. Nothing was installed on the normal MVS.
- Validation filled the load library of two staging copies (SE37). Cause: every build leaves the old program as dead space. `bank.py compress` frees it: 175 of 180 tracks. The normal MVS was not touched.
- MVS tasks on staging copy c, library compressed: T01 20261231-015149/-015331, T02 -015516/-015800, T05 -020106/-022504 (noop fails, oracle passes, teardown clean; T05 with 19 of 19 banking cases). T05 finished after this file was first pushed. Earlier runs on copies b and c failed on the full library (SE37) and do not count.
- T10 is retired: BKPOST has refused its incident since plan 04.
- T06 and T07 had stopped working with today's repository without anybody noticing; repaired (new task versions).

## Independent QA
docs/qa/plan-21B-22-review.md. First verdict on plan 22 FAIL: a later change had broken the reference solution of T11, and the blind folders were not blind. Both fixed and tested.
Not reviewed: `bank.py compress` and the retirement of T10 came after the last review round; they are covered by a unit test and the runs on staging copies above.
Open (LOW): older runs of the QA variants would still show their QA file in a blind folder; two hidden cases have limits (time-dependent case in T11, a repair in only one place passes T12 and is seen by the rubric only).
