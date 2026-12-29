---
name: test
description: Run the deterministic test suites - offline unit tests, the MVS regression suite (compile + run on MVS, compare with expected reports) and the mainframe capability probes.
argument-hint: "[SUITE] [--case NAME]"
---
1. `uv run python -m unittest discover -s tests/unit`
2. `uv run scripts/regress.py $ARGUMENTS` (all suites if none given).
3. `uv run scripts/probe.py` - capability probes (assembler, VSAM, SORT, GDG, PDS, COND, data formats) vs tests/probes/expected.json.
Report pass/fail per case with the evidence path and any diff. A failure is real until proven otherwise - do not edit expected.txt or expected.json to make a test pass.
