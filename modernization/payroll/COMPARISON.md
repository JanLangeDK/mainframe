# COBOL (MVS) vs Python — PAYROLL

Evidence: `results/compare/20261228-234056.json` (cases + 2,000 records), `results/compare/20261228-234106.json`
(20,000 records), MVS job outputs under `results/jobs/` (RVOLUME, R* regression jobs). (Git-ignored; rerun with the commands below.)

| Criterion | COBOL-68 on MVS 3.8j | Python 3.13 (Decimal) |
|---|---|---|
| Correctness, 5 hand-derived cases | 5/5 identical to expected | 5/5 identical to expected and to MVS output |
| Differential, 20,000 synthetic records (seed 42, 1% invalid) | reference | byte-identical report (20,009 lines) |
| Decimal arithmetic | COMP-3 packed decimal, COMPUTE ROUNDED (half-up) | `Decimal`, `quantize(0.01, ROUND_HALF_UP)`; half-up boundary case 49.995→50.00 tested |
| Performance, 20,000 records | GO step CPU 0.09 s (emulated 3033); whole job incl. compile/link/spool 3.2 s wall | 0.08 s wall incl. interpreter start |
| Source size | 136 code lines + 7 copybook lines | 67 code lines |
| Maintainability | fixed columns, period-scoped IF, no structured constructs (COBOL-68) | typed dataclass, pure functions, one validation function |
| Regression coverage | 5 cases on MVS (valid, every rejection reason, rounding up/down/half, max/min, blank card, empty file) + volume | same cases + volume, run offline in ms |

Notes / limits:
- Performance numbers are on Hercules emulation on Apple Silicon; they say nothing about real hardware.
- Equivalence is proven only for the tested input space (ASCII cards, 80 columns). Non-ASCII input is rejected by the
  reader tooling before reaching MVS.
- Python accepts the same record layout by slicing; no layout metadata is shared with the copybook (a drift risk —
  a future step could generate the layout from EMPREC.cpy).

Reproduce: `uv run scripts/regress.py payroll && uv run scripts/compare.py payroll --volume 20000`
