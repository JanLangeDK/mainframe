# Plan 40, control slice: one controlled improvement, and the research report — 2027-01-02

| | Status |
|---|---|
| **Control slice** | **accepted** |
| **Empirical trial** | **not run** |
| Human baseline | **unavailable** |

**Accepting the controls says nothing about the question of the plan.** No model was measured.

| Item | Value |
|---|---|
| Approval | owner, 2027-01-02: continue the plans until a decision is needed. No paid run, no push, no change of an application |
| Protocol | `evaluation/process/improvement/`; sha256 of its `frozen.json`: d9ca0682707c4405… |
| Controls | `uv run scripts/improvement.py control`: **37 of 37** (results/phase-p/controls.txt) |
| Show it | `uv run scripts/improvement.py show` |
| Independent QA | [docs/qa/plan-40-review.md](../../qa/plan-40-review.md) |
| Common acceptance, demonstrations, unchanged banks | [PHASE-P-common-acceptance.md](PHASE-P-common-acceptance.md) |
| Paid runs | none, 0 USD |
| Helper agents, tokens as the client reported | reviewer: 121,935 and 171,027 at the end of its two rounds on plans 38 to 40; the later one most likely contains the earlier |
| Own session, remaining allowance, time of people | unavailable |

## Criteria of the plan
| Criterion | Result |
|---|---|
| Promotion, rejection, way back | one change, 1 to 2 of 4 fresh cases right; three bad successors and a new severe mistake rejected; both versions stay readable |
| Fresh cases kept from whoever proposes; judge can not be changed | a control for each way around it that we and the reviewers found |
| Report with figures, kinds and scope | [docs/AI-NATIVE-PROCESS-RESEARCH.md](../../AI-NATIVE-PROCESS-RESEARCH.md): it says that none of the eight questions is answered |
| Pending approvals listed | there, last table |

## Limits
- **The last medium finding was repaired after the final review**; the repair has a control and a deliberate fault, but no reviewer has seen it.
- The improvement is staged: the first version was written with known mistakes.
- Roles are names in a program; the fresh cases are public.
- The report can only report preparedness, because nothing was measured.
- Author, curators, second authors and reviewers are models of one family.

## Rollback
`git revert` of the commits named with plan 40. Nothing was installed.

## Next checkpoint (proposed, not started)
After a first block of another plan: sealed fresh cases and a runner. A paid run needs its own approval.
