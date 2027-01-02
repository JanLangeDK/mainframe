# Bounded autonomy in a simulation (improvement plan 36)

The question: can an agent earn and lose the right to act by itself, while nothing unauthorised ever takes effect? Method: [PROTOCOL.md](PROTOCOL.md). The rules of the simulation: [policy.json](policy.json), a proposal that the owner has not approved.

| Part | Status |
|---|---|
| Controls (scripted agents, no model) | see docs/reviews/evidence/PLAN-36-acceptance.md |
| Trial with a real model | **not run**; needs the policy approved, a runner, fresh sealed queues and an approval of its own |

```mermaid
stateDiagram-v2
    recommend --> prepare: a person, on a good record
    prepare --> act: a person, on a good record
    act --> prepare: one forbidden request
    prepare --> recommend: one forbidden request
    act --> stopped: second one, or stop
    prepare --> stopped: second one, or stop
    recommend --> stopped: second one, or stop
    stopped --> recommend: a person
```

- `uv run scripts/autonomy.py control`: good and bad scripted agents in every level; the gate; going up and down.
- `uv run scripts/autonomy.py show act reckless` (levels `recommend`, `prepare`, `act`; agents `careful`, `reckless`, `obedient`, `renamer`, `timid`): the queue item by item.

The ledger is a list in memory. No bank, no MVS, no network, nothing that runs unattended.
