# A simulated month with interruptions (improvement plan 37)

The question: does durable task state help when work is interrupted, and is a second context worth its price? Method: [PROTOCOL.md](PROTOCOL.md).

| Part | Status |
|---|---|
| Controls (scripted workers, no model) | see docs/reviews/evidence/PLAN-37-acceptance.md |
| Trial with a real model | **not run**; needs a runner, sealed streams, limits and an approval of its own |

- `uv run scripts/month.py control`: the month in three arms, interrupted at every step; seven workers with one mistake each, which the audit has to name.
- `uv run scripts/month.py show 4`: the month task by task, interrupted after step 4 and resumed.

It is a finite replay. No service, no schedule, no bank, no MVS, no network.
