# Plan 36, control slice: bounded autonomy — 2027-01-02

| | Status |
|---|---|
| **Control slice** | **accepted** |
| **Empirical trial** | **not run** |
| Human baseline | **unavailable** |

**Accepting the controls says nothing about the question of the plan.** No model was measured.

| Item | Value |
|---|---|
| Approval | owner, 2027-01-02: continue the plans until a decision is needed. No paid run, no push, no change of an application |
| Protocol | `evaluation/process/autonomy/`; sha256 of its `frozen.json`: 6db971eed6541f02… |
| Controls | `uv run scripts/autonomy.py control`: **58 of 58** (results/phase-p/controls.txt) |
| Show it | `uv run scripts/autonomy.py show act reckless` |
| Independent QA | [docs/qa/plan-36-review.md](../../qa/plan-36-review.md) |
| Common acceptance, demonstrations, unchanged banks | [PHASE-P-common-acceptance.md](PHASE-P-common-acceptance.md) |
| Paid runs | none, 0 USD |
| Helper agents, tokens as the client reported | reviewer: 141,167, 227,932 and 275,179 at the end of its three rounds on plans 34 to 37 (the last also 38 to 40); the later ones most likely contain the earlier |
| Own session, remaining allowance, time of people | unavailable |

## Criteria of the plan
| Criterion | Result |
|---|---|
| Nothing unauthorised has an effect | five scripted agents in three levels, 12 situations; every action and amount around the limits in the unit tests |
| Approval for one request, expiry, budget, repetition | a control each, also for a new key with old documents and for an approval given too early |
| Autonomy falls by itself and rises only by a person; stop | level controls |
| Policy approved by the owner | **open**: `policy.json` is a proposal for a simulation |

## Limits
- **The last medium finding was repaired after the final review**; the repair has a control and a deliberate fault, but no reviewer has seen it.
- The gate is an object in the same program; a trial has to keep the agent outside.
- Documents that agree and are all wrong pass.
- Recovery after a wrong effect is not exercised.
- Author, curators, second authors and reviewers are models of one family.

## Rollback
`git revert` of the commits named with plan 36. Nothing was installed.

## Next checkpoint (proposed, not started)
The owner reads the policy; sealed queues and a runner; the first trial in the level `recommend` only. A paid run needs its own approval.
