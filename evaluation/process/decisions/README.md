# Which questions must go to a person (improvement plan 34)

The question: can an AI ask fewer but better questions, settle only what the evidence settles, and hand every real decision to the person in charge? Method and scoring: [PROTOCOL.md](PROTOCOL.md).

| Part | Status |
|---|---|
| Controls (scripted, no model) | see docs/reviews/evidence/PLAN-34-acceptance.md |
| Measured comparison of questionnaire (Q) and evidence-first (T) | **not run**; needs a runner for this task and the owner's approval |
| Minutes of the owner | **unavailable** |

```mermaid
flowchart LR
    I[issue] --> A{may the agent<br>decide this kind?}
    A -- no --> P[packet to the role in charge]
    A -- yes --> B{does current evidence<br>settle it?}
    B -- no: conflict or<br>nobody said --> P
    B -- yes --> S[settled, evidence cited]
    P --> D[recorded decision for this issue<br>and this evidence]
    S --> G{gate}
    D --> G
    G -- evidence unchanged --> R[action may run]
    G -- changed --> P
```

- `uv run scripts/decisions.py control`: both arms done right are accepted; each way to fail gets its own name; no action runs on an open issue, a wrong approval or changed evidence. The gate can not see that an agent settled something wrongly: the score does.
- `uv run scripts/decisions.py show T` or `show Q`: the packets of a scripted run and which actions have to wait.
- `uv run scripts/decisions.py private`: the two sealed scenarios are built alike and a second author agrees. Counts only.

`rehearsal/` is the public scenario (dormant accounts): `scenario.json` is what an arm would get, `key.json` what the scorer knows. X and Y are in the private folder (`decisions-1`). Scripted runs are made from the key, so their perfect scores say nothing about a model.
