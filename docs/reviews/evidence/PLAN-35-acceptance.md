# Plan 35, control slice: register of knowledge — 2027-01-02

| | Status |
|---|---|
| **Control slice** | **accepted** |
| **Empirical trial** | **not run** |
| Human baseline | **unavailable** |

**Accepting the controls says nothing about the question of the plan.** No model was measured.

| Item | Value |
|---|---|
| Approval | owner, 2027-01-02: continue the plans until a decision is needed. No paid run, no push, no change of an application |
| Protocol | `evaluation/process/knowledge/`; sha256 of its `frozen.json`: 71a744a77f568150… |
| Controls | `uv run scripts/knowledge.py control`: **40 of 40** (results/phase-p/controls.txt) |
| Show it | `uv run scripts/knowledge.py show E` |
| Independent QA | [docs/qa/plan-35-review.md](../../qa/plan-35-review.md) |
| Common acceptance, demonstrations, unchanged banks | [PHASE-P-common-acceptance.md](PHASE-P-common-acceptance.md) |
| Paid runs | none, 0 USD |
| Helper agents, tokens as the client reported | curator 108,667; second author 76,696; reviewer: 141,167, 227,932 and 275,179 at the end of its three rounds on plans 34 to 37 (the last also 38 to 40); the later ones most likely contain the earlier |
| Own session, remaining allowance, time of people | unavailable |

## Criteria of the plan
| Criterion | Result |
|---|---|
| Facts, exceptions, defects, changed rules, contradictions and gaps kept apart | 12 topics in the agreed mix; 24 ways to answer, each with its own result |
| Origin and owner of every entry | cited lines are checked; the owner comes from the pack; an agent that writes itself in settles nothing |
| A changed source marks what depends on it | `use` controls |
| Independent key | second author agrees on 12 of 12 public and 24 of 24 sealed topics (value and status, not lines) |

## Limits
- The arm with more sources can know more: part of any advantage is built in.
- Topics and options are given. Small packs written for this purpose.
- Author, curators, second authors and reviewers are models of one family.

## Rollback
`git revert` of the commits named with plan 35. Nothing was installed.

## Next checkpoint (proposed, not started)
Instructions of both arms, model, limits and runner, then a request for one block. A paid run needs its own approval.
