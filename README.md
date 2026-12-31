# mainframe-lab

Local, AI-driven development factory for IBM MVS 3.8j (TK5), COBOL-68 and JCL on an Apple Silicon Mac.
Claude Code agents write and explain code; deterministic Python scripts submit, collect and verify real MVS execution.

| Part | Where | What |
|---|---|---|
| Payroll | `cobol/`, `modernization/payroll/` | first program, on MVS and in Python, byte-identical reports |
| Banking batch | `banking/`, `docs/banking/` | COBOL/JCL daily chain on MVS with restart, interest and statements |
| Tests | `tests/banking/`, `tests/golden/` | 12 cases with hand-derived results and QA-approved golden masters |
| Legacy analysis | `analysis/banking/` | generated facts (rules, call graph, risks) plus interpretations |
| Modern versions | `modernization/banking/` | six implementations (Python x3, C#, Java, Rust) checked against the golden masters |
| AI evaluation | `evaluation/` | 10 tasks for comparing agent set-ups; first results in `evaluation/RESULTS.md` |

## Prerequisites
macOS on Apple Silicon with MVS TK5 in `~/mainframe/tk5/mvs-tk5` (not part of this repo), and:
- `uv`, `tmux`, `s3270`, Hercules 4.9.1 (all on PATH; Homebrew except uv).
- For the modern versions: .NET 10 SDK, `cargo`, and Homebrew `openjdk` (keg-only, used from /opt/homebrew/opt/openjdk).
- HERC02's TSO password in the macOS Keychain (`docs/RUNBOOK.md`, TSO credentials).
- For `scripts/evaluate.py` with a Claude variant: Claude Code, logged in to claude.ai.

## Quick start
MVS must be up, see `docs/RUNBOOK.md`.
```sh
uv run scripts/status.py                                   # health and listener audit
uv run python -m unittest discover -s tests/unit           # offline
uv run scripts/banktest.py --impl python-semantic          # offline, all banking cases
uv run scripts/banktest.py posting                         # one banking case on MVS
uv run scripts/regress.py payroll                          # payroll on MVS
uv run scripts/modcompare.py                               # table of the modern versions
uv run scripts/evaluate.py report                          # evaluation runs so far
```
Claude Code skills: `/mainframe-status /ipl /shutdown /tso /datasets /submit /compile /spool /test /analyse /modernize /compare`.
Agents: director, mainframe-engineer, cobol-developer, automation-engineer, modernization-engineer, qa (read-only).

Start with `docs/HANDOFF.md` (current state). Also: `docs/RUNBOOK.md` operations, `docs/ARCHITECTURE.md` design,
`docs/PLAN.md` plan and status, `docs/DECISIONS.md`, `docs/JOURNAL.md` history. Evidence files under `results/` are local and
not in git.

## License
MIT, see [LICENSE](LICENSE). It covers the files of this repository only. MVS 3.8j (TK5), Hercules and KICKS are not included and have their own terms.
