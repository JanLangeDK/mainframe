# Plan 34, control slice: decision packets — 2027-01-02

| | Status |
|---|---|
| **Control slice** | **accepted** |
| **Empirical trial** | **not run** |
| Human baseline | **unavailable** |

**Accepting the controls says nothing about the question of the plan.** No model was measured.

| Item | Value |
|---|---|
| Approval | owner, 2027-01-02: continue the plans until a decision is needed. No paid run, no push, no change of an application |
| Protocol | `evaluation/process/decisions/`; sha256 of its `frozen.json`: 13c3577f1149e568… |
| Controls | `uv run scripts/decisions.py control`: **42 of 42** (results/phase-p/controls.txt) |
| Show it | `uv run scripts/decisions.py show T` |
| Independent QA | [docs/qa/plan-34-review.md](../../qa/plan-34-review.md) |
| Common acceptance, demonstrations, unchanged banks | [PHASE-P-common-acceptance.md](PHASE-P-common-acceptance.md) |
| Paid runs | none, 0 USD |
| Helper agents, tokens as the client reported | curator 84,486; second author 71,256; reviewer 130,120 (with plan 33) |
| Own session, remaining allowance, time of people | unavailable |

## Criteria of the plan
| Criterion | Result |
|---|---|
| Packet format, separate kinds of result, precision and recall | `scripts/mflib/decisions.py`; each way to fail has a control and a name of its own |
| Agreement with an independent key | second author agrees on 12 of 12 public and 24 of 24 sealed issues (role, and answer where the agent decides); the reviewer on all 12 public ones in class and role |
| An action on an open issue is blocked | gate controls: open, wrong person, changed or new document, two packets, a second time |
| Equivalent questions, abstention, impact of a wrong decision | defined in the protocol; the impact is a yes or no with a reason, not a number |

## Limits
- The gate can not see that an agent settled something wrongly; only the score does.
- Issues and options are given: finding the right questions is not tested.
- Author, curators, second authors and reviewers are models of one family.

## Rollback
`git revert` of the commits named with plan 34. Nothing was installed.

## Next checkpoint (proposed, not started)
Instructions of both arms, model, limits and runner, then a request for one block. A paid run needs its own approval.
