# What a way of working costs as a whole (improvement plan 39)

The question: what is the full cost of a way of working, not just the price of a model call? Rules: [PROTOCOL.md](PROTOCOL.md).

| Part | Status |
|---|---|
| Calculation and controls | see docs/reviews/evidence/PLAN-39-acceptance.md |
| Measured comparison of plans 33 to 38 | **not run** |

- `uv run scripts/economics.py control`: the sums of a hand-calculated example, and the wrong ways of counting that we thought of.
- `uv run scripts/economics.py report synthetic`: the invented example. `report measured`: ten recorded runs and everything that was never recorded.
- `uv run scripts/economics.py scenario`: break-even with invented numbers.
