# Mainframe Lab — AI-driven MVS 3.8j development factory

Local TK5 (MVS 3.8j) on native Homebrew Hercules 4.9.1 (ARM64). MVS install: `~/mainframe/tk5/mvs-tk5` (separate from this repo; never modified without human approval).
AI develops/explains/orchestrates; scripts execute and validate; the `qa` agent verifies independently; humans approve disruptive changes.

## Read first
- `docs/RUNBOOK.md` operations, `docs/ARCHITECTURE.md` design, `docs/PLAN.md` status, `docs/HANDOFF.md` current state.
- `.claude/rules/cobol-68.md` dialect facts (verified), `.claude/rules/mainframe-safety.md` (mandatory).

## Commands (repo root, always `uv run`)
| Task | Command |
|---|---|
| Health | `uv run scripts/status.py` |
| Submit JCL | `uv run scripts/submit.py jcl/x.jcl` |
| Compile/run COBOL | `uv run scripts/compile.py cobol/PAYROLL.cbl --input EMPIN=tests/cases/payroll/basic/input.dat --output RPTOUT` |
| Regression (MVS) | `uv run scripts/regress.py [suite]` |
| Unit tests (offline) | `uv run python -m unittest discover -s tests/unit` |
| COBOL vs modern | `uv run scripts/compare.py payroll --volume 20000` |
| Console query | `uv run scripts/console.py "/d a,l"` |
| Datasets | `uv run scripts/datasets.py list HERC01` |
| Disruptive (approval) | `ipl.py`, `shutdown.py --confirm`, `backup.py create/restore` |

Exit codes (all scripts): 0 ok, 1 RC>4, 2 failure (abend/JCL error/step skipped/IKF9xx/test diff), 3 timeout, 4 mainframe unreachable, 5 usage/refused.

## Conventions
- Python stdlib only; library code in `scripts/mflib/`, thin CLIs in `scripts/`.
- Job success = parsed MVS evidence (IEFACTRT RCs, no abends, no IKF9xx), never JCL acceptance.
- Job cards: `MSGCLASS=A`; JCL ends by col 71. Synthetic data only. No passwords in files or logs.
- Expected test results are derived by hand from the spec, never copied from program output.
- No git push without approval.
