# Plan 38, control slice: one skill for many branches — 2027-01-02

| | Status |
|---|---|
| **Control slice** | **accepted** |
| **Empirical trial** | **not run** |
| Human baseline | **unavailable** |

**Accepting the controls says nothing about the question of the plan.** No model was measured.

| Item | Value |
|---|---|
| Approval | owner, 2027-01-02: continue the plans until a decision is needed. No paid run, no push, no change of an application |
| Protocol | `evaluation/process/skills/`; sha256 of its `frozen.json`: 7802fed465c53751… |
| Controls | `uv run scripts/skills.py control`: **37 of 37** (results/phase-p/controls.txt) |
| Show it | `uv run scripts/skills.py show` |
| Independent QA | [docs/qa/plan-38-review.md](../../qa/plan-38-review.md) |
| Common acceptance, demonstrations, unchanged banks | [PHASE-P-common-acceptance.md](PHASE-P-common-acceptance.md) |
| Paid runs | none, 0 USD |
| Helper agents, tokens as the client reported | curator 79,052; reviewer: 121,935 and 171,027 at the end of its two rounds on plans 38 to 40; the later one most likely contains the earlier |
| Own session, remaining allowance, time of people | unavailable |

## Criteria of the plan
| Criterion | Result |
|---|---|
| Standard and valid local setting respected, others asked about | five kinds of branch; settings on, above and below the limit |
| Offered, claimed and read kept apart | read only from the log; the claim beside it |
| Versions | a changed text, a gap, two in use and a draft are noticed |
| Things made uniform are seen | also when the answer names the local setting but works with the standard |
| Private expectations before the skill | **not in this order**: the skill was written first. The curator of the sealed branches did not read it; the calculation agrees on 10 of 10 |

## Limits
- Scripted answers only; the log is scripted too.
- The standard already says most of what the skill says.
- The skill is not installed anywhere.
- Author, curators, second authors and reviewers are models of one family.

## Rollback
`git revert` of the commits named with plan 38. Nothing was installed.

## Next checkpoint (proposed, not started)
Instructions of both arms, model, limits and runner, then a request for one block. A paid run needs its own approval.
