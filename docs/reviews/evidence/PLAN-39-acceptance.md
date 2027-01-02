# Plan 39, control slice: cost of whole ways of working — 2027-01-02

| | Status |
|---|---|
| **Control slice** | **accepted** |
| **Empirical trial** | **not applicable without measured runs: not run** |
| Human baseline | **unavailable** |

**Accepting the controls says nothing about the question of the plan.** No model was measured.

| Item | Value |
|---|---|
| Approval | owner, 2027-01-02: continue the plans until a decision is needed. No paid run, no push, no change of an application |
| Protocol | `evaluation/process/economics/`; sha256 of its `frozen.json`: 316b227921a417f2… |
| Controls | `uv run scripts/economics.py control`: **51 of 51** (results/phase-p/controls.txt) |
| Show it | `uv run scripts/economics.py report measured` |
| Independent QA | [docs/qa/plan-39-review.md](../../qa/plan-39-review.md) |
| Common acceptance, demonstrations, unchanged banks | [PHASE-P-common-acceptance.md](PHASE-P-common-acceptance.md) |
| Paid runs | none, 0 USD |
| Helper agents, tokens as the client reported | reviewer: 121,935 and 171,027 at the end of its two rounds on plans 38 to 40; the later one most likely contains the earlier |
| Own session, remaining allowance, time of people | unavailable |

## Criteria of the plan
| Criterion | Result |
|---|---|
| Calculation as by hand | invented example, scenarios and recorded runs; the reviewer calculated all of them again |
| Unknown is not zero, failed runs count, nothing twice | a control each |
| Measured and invented apart | two folders, two labels; ten recorded runs of plans 23 and 30 |
| No claim of a saving | none; time of people, preparation, discovery and infrastructure were never recorded |

## Limits
- The recorded runs are programming tasks; they say nothing about a whole process.
- No run of plans 33 to 38 exists to be calculated.
- Author, curators, second authors and reviewers are models of one family.

## Rollback
`git revert` of the commits named with plan 39. Nothing was installed.

## Next checkpoint (proposed, not started)
The events of the first approved block of plan 33. A paid run needs its own approval.
