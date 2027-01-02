# Knowledge from scattered sources (improvement plan 35)

The question: can an AI rebuild how a process works from code, procedures, examples, notes and interviews, and still say what contradicts itself and what nobody knows? Method and scoring: [PROTOCOL.md](PROTOCOL.md).

| Part | Status |
|---|---|
| Controls (scripted, no model) | see docs/reviews/evidence/PLAN-35-acceptance.md |
| Measured comparison of code alone (S) and all sources (E) | **not run**; needs a runner for this task and the owner's approval |

- `uv run scripts/knowledge.py control`: right registers are accepted in both arms; every false claim gets its own name.
- `uv run scripts/knowledge.py show E` or `show S`: the register of a scripted run with its sources and score.
- `uv run scripts/knowledge.py change S1`: what has to be checked again when this source changes.
- `uv run scripts/knowledge.py private`: the two sealed packs are built alike and a second author agrees. Counts only.

`rehearsal/` is the public pack: `pack.json` is what an arm would get (S only its code), `key.json` what the scorer knows, `second.json` the judgement of the second author. X and Y are in the private folder (`knowledge-1`). Scripted runs are made from the key, so their perfect scores say nothing about a model.
