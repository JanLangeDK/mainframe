---
name: compare
description: Compare a COBOL program on MVS with its modern implementation - correctness on all regression cases plus a large deterministic volume run, timing and complexity.
argument-hint: "[SUITE] [--volume N]"
---
1. Ensure a recent passing MVS regression run exists (`uv run scripts/regress.py <suite>`).
2. Run `uv run scripts/compare.py $ARGUMENTS` (e.g. `payroll --volume 20000`).
3. Report equivalence per case, timings (MVS job wall clock, GO step CPU, modern wall clock), and SLOC (`grep -cv '^ *$\|^      \*'` on COBOL vs Python). Update modernization/<program>/COMPARISON.md with evidence paths.
