---
name: test
description: Run the deterministic test suites - offline parser unit tests and the MVS regression suite (compile + run on MVS, compare with expected reports).
argument-hint: "[SUITE] [--case NAME]"
---
1. `uv run python -m unittest discover -s tests/unit`
2. `uv run scripts/regress.py $ARGUMENTS` (all suites if none given).
Report pass/fail per case with the evidence path and any diff. A failure is real until proven otherwise - do not edit expected.txt to make a test pass.
