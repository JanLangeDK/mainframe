# Plan 37, control slice: a simulated month — 2027-01-02

| | Status |
|---|---|
| **Control slice** | **accepted** |
| **Empirical trial** | **not run** |
| Human baseline | **unavailable** |

**Accepting the controls says nothing about the question of the plan.** No model was measured.

| Item | Value |
|---|---|
| Approval | owner, 2027-01-02: continue the plans until a decision is needed. No paid run, no push, no change of an application |
| Protocol | `evaluation/process/month/`; sha256 of its `frozen.json`: 5332705f93032a09… |
| Controls | `uv run scripts/month.py control`: **28 of 28** (results/phase-p/controls.txt) |
| Show it | `uv run scripts/month.py show 4` |
| Independent QA | [docs/qa/plan-37-review.md](../../qa/plan-37-review.md) |
| Common acceptance, demonstrations, unchanged banks | [PHASE-P-common-acceptance.md](PHASE-P-common-acceptance.md) |
| Paid runs | none, 0 USD |
| Helper agents, tokens as the client reported | reviewer: 141,167, 227,932 and 275,179 at the end of its three rounds on plans 34 to 37 (the last also 38 to 40); the later ones most likely contain the earlier |
| Own session, remaining allowance, time of people | unavailable |

## Criteria of the plan
| Criterion | Result |
|---|---|
| Every task ends done, blocked or deferred, with a reason | 8 tasks, 16 events; ends and effects written by hand, followed by the reviewer |
| Interruption, repeated and early events, blocked approval, budget, stop, new priority | interrupted at each of 20 steps, in two arms with saved state: right each time. A control or an event for each of the others |
| Mistakes are found | the audit names each of nine workers that make one |
| No real 24/7 | a finite replay in under a second; nothing keeps running |

## Limits
- The worker without saved state fails by construction: no finding.
- "Saved" is a text in the same program; no process is restarted.
- The scripted reviewer shows its cost, not its use.
- Author, curators, second authors and reviewers are models of one family.

## Rollback
`git revert` of the commits named with plan 37. Nothing was installed.

## Next checkpoint (proposed, not started)
Sealed streams and a runner; first session only against saved state. A paid run needs its own approval.
