# Plan 26: accuracy of the discovered rules — accepted 2026-12-31

**Result of the recorded run: 37 of 41 listed facts complete, 4 in part, none missing or contradicted; the private variation 6 of 6.** What this supports and what not: evaluation/blind/RESULTS.md.

| Item | Value |
|---|---|
| New | `scripts/score.py`, `scripts/mflib/scoring.py`, `evaluation/blind/scoring/` (rubric, controls, scorecards), evaluation/blind/RESULTS.md |
| Decision | D-046 |
| Start / frozen / suite | 845924b / bd8bea5 (22:39:50, before the answer was read) / ea90773. Afterwards `score.py` was tied to the run that a map names, and documents were added |
| Paid runs | none through the relay. Readers, author of the controls and reviewer were agents of this Claude Code session |
| Tokens | reported by agents: controls 70,047; readers 135,467 and 130,518; reviewer 297,077 (total of its session over plans 25 and 26) |

## Criteria
| Criterion | Result |
|---|---|
| Empty answer zero, perfect answer full, false and duplicate rules do not help, ambiguity not punished | 17 controls, written by an agent that knew only the rubric; all matched at the first run (`score.py control`, unit tests) |
| Counts reproducible; reasons, citations, uncertainty visible | the reviewer counted by hand and got the same numbers. Every statement has a reason and a separate mark for its citation, in the private maps; checksums of the maps in scoring/result-1*.json |
| Actual scores, no claim beyond the scope | evaluation/blind/RESULTS.md, worded after the reviewer's advice |

## Evidence
- Two independent maps differ in the state of one atom (A11); the third reader took the stricter one. On single statements they differ at least seven more times.
- By program: all values of the private variation stand in one rule of the answer, the published value does not occur in it.
- The checksum of the answer is the one recorded after the run. Private folder as sealed (results/plan26/private.txt).
- Acceptance suite at ea90773: **53 of 53** (results/acceptance/20261231-224251). Final code: 228 unit tests, controls and offline check.
- Demonstrations: 3270 with a transfer, 27 screens (results/staging-a/smoke/20261231-231121.txt); .NET bank `webtest.py demo`, pass. Normal MVS healthy, .NET bank of the owner answering; neither was changed.
- .NET-readiness gate: no change of rules, contracts, fixtures or golden masters.

## Independent QA
docs/qa/plan-26-review.md: PASS WITH FINDINGS. Done: checksums published, both kinds of disagreement stated, score tied to its run, limits stated. Left for version 2: atoms stated by two rules together, gaps and overlaps in the
list, badly chosen ambiguous atoms, a control for the certainty numbers. The reviewer had reviewed plans 24 and 25 and was the third reader too. The change of `score.py` after the review was not reviewed again.

## Limits
- One run, one model, a small and readable program, readers of one model family, a list written by this project.
- The edge cases were decided by the third reader and not put before the owner: the rubric settled them.
- That the readers did not see each other's maps rests on their instructions and reports. The maps lie outside the seal, so only the published checksums show a later change.

## Show it
`uv run scripts/score.py control`, then evaluation/blind/RESULTS.md. The banks: docs/online/PRESENTER.md and modernization/online/DEMO.md.
