# COBOL (MVS) vs Python — PAYROLL

Evidence (git-ignored, reproducible): `results/compare/20261229-001252.json`, MVS job RVOLUME (JES2 job 58) under
`results/jobs/`, regression `results/regression/` (6 cases). Report capture is the exact class-Z dataset.

| Criterion | COBOL-68 on MVS 3.8j | Python 3.13 (Decimal) |
|---|---|---|
| Correctness, 6 hand-derived cases | 6/6 identical to expected | 6/6 identical to expected and to captured MVS reports |
| Differential, 20,000 synthetic records (seed 42) | reference | byte-identical, 20,009 lines |
| Decimal arithmetic | COMP-3, COMPUTE ROUNDED (half-up) | `Decimal.quantize(0.01, ROUND_HALF_UP)`; cases where half-up ≠ truncation: 49.995→50.00, 2,688.975→2,688.98, 0.027→0.03 |
| Performance, 20,000 records — **CPU** | GO step 0.11 s (emulated S/370 3033 on Hercules) | compute 0.047 s; whole process 0.083 s |
| Performance, 20,000 records — **elapsed** | GO step 0.12 s; full round-trip (submit, compile, link, run, spool, capture) 4.13 s | compute 0.047 s; whole process incl. uv + interpreter start 0.088 s |
| Source size | 136 code lines + 7 copybook lines | 67 code lines |
| Maintainability | fixed columns, period-scoped IF, no structured constructs | dataclass, pure functions, one validation function |
| Regression coverage | 6 MVS cases: every rejection reason, rule precedence, sign/lowercase/embedded/leading-space salary, partly blank ID, short line, blank card mid and at end, empty file, rounding up/down/half, min/max | same cases offline in ms + volume |

Notes / limits:
- MVS figures are emulated-hardware times on Apple Silicon; they say nothing about real mainframes. MVS step times have
  0.01 s resolution, so small cases are not compared.
- Trailing blanks in report lines are not observable through the printer emulation; record length is fixed by the FD.
- The Python record layout duplicates EMPREC.cpy by slicing (drift risk).

Reproduce: `uv run scripts/regress.py payroll && uv run scripts/compare.py payroll --volume 20000`
