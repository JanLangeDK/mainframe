# mainframe-lab

Local, AI-driven development factory for IBM MVS 3.8j (TK5), COBOL-68 and JCL on an Apple Silicon Mac.
Claude Code agents write and explain code; deterministic Python scripts submit, collect and verify real MVS execution.

- First application: `cobol/PAYROLL.cbl` — synthetic payroll (validation, annual salary, 7.5% pension ROUNDED), compiled and run **on MVS**.
- Modern equivalent: `modernization/payroll/payroll.py` — byte-identical reports, proven on 5 cases + 20,000-record differential run.

Quick start (MVS must be up — see `docs/RUNBOOK.md`):
```sh
uv run scripts/status.py
uv run scripts/regress.py payroll
uv run scripts/compare.py payroll --volume 20000
```
Claude Code skills: `/mainframe-status /ipl /shutdown /tso /datasets /submit /compile /spool /test /analyse /modernize /compare`.
Agents: director, mainframe-engineer, cobol-developer, automation-engineer, modernization-engineer, qa (read-only).

Docs: `docs/ARCHITECTURE.md`, `docs/PLAN.md`, `docs/RUNBOOK.md`, `docs/DECISIONS.md`, `docs/JOURNAL.md`, `docs/HANDOFF.md`.
