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
| Banking (MVS) | `uv run scripts/bank.py build NAME` / `day YYYYMMDD [--transactions F] [--restart]` / `reset` |
| Banking tests (MVS) | `uv run scripts/banktest.py [case]` (tests/banking/*/case.json) |
| Banking tests (modern, offline) | `uv run scripts/banktest.py --impl NAME [case]` (names: modernization/banking/implementations.json) |
| Modern versions compared | `uv run scripts/modcompare.py` |
| Online pilot (KICKS, MVS) | `uv run scripts/obank.py build [NAME]` / `reset` / `day YYYYMMDD [--restart]` / `run OBLIST` (OBARCH: archive) (docs/online/DEMO.md) |
| Demonstration for people | `docs/online/PRESENTER.md`; skills `/bank-status` `/bank-demo` `/bank-day` `/bank-test` |
| Online pilot tests (MVS, 3270) | `uv run scripts/onlinetest.py [main] [guards] [concurrent]` |
| Workflow cases of the online contract (modernization/online/CONTRACT.md) | `uv run scripts/equivalence.py --show` / `scripts/staging.py run equivalence.py [CASE]` |
| .NET online bank (no MVS) | modernization/online/README.md, DEMO.md (beside the mainframe; compared: docs/online/COMPARISON.md); tests `uv run scripts/equivalence.py --impl dotnet` (or `web`: through its pages) / `uv run scripts/webtest.py` |
| Staging MVS a/b/c (own disks, ports +10000...) | `uv run scripts/staging.py [--name b] run SCRIPT ARGS` (ipl.py, obank.py ..., see RUNBOOK) |
| Whole acceptance suite, parallel on staging | `uv run scripts/acceptance.py` |
| Real c3270 demonstration | `uv run scripts/smoke.py` (read-only) / `scripts/staging.py run smoke.py --transfer` |
| Job with unknown outcome (after a timeout) | `uv run scripts/inflight.py [resolve]` (never resubmit; RUNBOOK) |
| Golden masters | `uv run scripts/golden.py status` / `capture RUN.json` / `accept CASE --review docs/qa/F.md` |
| Legacy analysis (offline) | `uv run scripts/analyse.py [--check]` -> analysis/banking/ (facts) + interpretations.json |
| Capability probes (MVS) | `uv run scripts/probe.py [name]` (see docs/CAPABILITIES.md) |
| Everything without MVS (reviewer, CI) | `uv run scripts/offline.py` |
| Independent QA of a commit (snapshot, sandbox) | `uv run scripts/qarun.py COMMIT offline` / `modern NAME` / `online SCENARIO --copy c` / `bank CASE` (RUNBOOK) |
| Release evidence | `uv run scripts/release.py create NAME --acceptance DIR --review F.md --verdict V` / `verify` (docs/releases/README.md) |
| Unit tests (offline) | `uv run python -m unittest discover -s tests/unit` |
| AI evaluation | `uv run scripts/evaluate.py validate [TASK]` / `probe` / `variants` / `report` / `blind` / `read` (paid) / `grade` / `unblind` (see evaluation/README.md; results: evaluation/RESULTS.md; a new batch needs approval) |
| AI evaluation, real agents (approval: costs money) | `uv run scripts/evaluate.py run TASK --variant V --model M` |
| Bank without its documents, for blind experiments | `uv run scripts/blind.py export FOLDER` / `probe` / `control` / `private` (evaluation/blind/README.md; never show what is in `~/mainframe/evaluator-private`) |
| Blind discovery (plan 25) | `uv run scripts/discover.py control` (no model) / `run` (paid: only with the owner's approval of the number of runs in evaluation/blind/discovery/config.json) |
| Score of a discovery answer (plan 26) | `uv run scripts/score.py control` / `compare ONE TWO` / `run MAP` (evaluation/blind/scoring/RUBRIC.md; prints counts and ids only) |
| Roles kept apart (plan 28) | `uv run scripts/roles.py make/check ROLE FOLDER` / `probe ROLE`; `uv run scripts/daycases.py control` / `private` (evaluation/blind/roles/README.md) |
| Build from the contract alone (plan 31) | `uv run scripts/build.py control` / `probe` (no model) / `run` (paid: only with the owner's approval) / `judge RUN` (evaluation/blind/build/README.md) |
| Ways of working compared (plan 33) | `uv run scripts/process.py control` / `rehearse` (scripted stand-in, 20 s) / `show B` / `show C` / `private` (no model; evaluation/process/README.md; `try` (difficulty of the harder task) and `run` are paid and refused until the owner approves a number of them) |
| Phase P, other controls (plans 34 to 40, no model, no MVS) | `uv run scripts/decisions.py`, `knowledge.py`, `autonomy.py`, `month.py`, `skills.py`, `economics.py`, `improvement.py`: each `control` and `show` (economics: `report measured`); state of the research: docs/AI-NATIVE-PROCESS-RESEARCH.md |
| Planted faults (plan 27) | `uv run scripts/mutate.py control` / `run` (private; prints counts) / `task FOLDER` (evaluation/blind/mutation/README.md) |
| COBOL vs modern | `uv run scripts/compare.py payroll --volume 20000` |
| Console query | `uv run scripts/console.py "/d a,l"` |
| Datasets | `uv run scripts/datasets.py list HERC01` |
| TSO (Keychain) | `uv run scripts/tso.py probe` / `run "TIME"` |
| Disruptive (approval) | `ipl.py`, `shutdown.py --confirm`, `backup.py create/restore` |

Exit codes (all scripts): 0 ok, 1 RC>4 (status.py: MVS not responding), 2 failure (abend/JCL error/step skipped/IKF9xx/test diff), 3 timeout, 4 mainframe unreachable, 5 usage/refused.

## Conventions
- Python stdlib only; library code in `scripts/mflib/`, thin CLIs in `scripts/`.
- Job success = parsed MVS evidence (IEFACTRT RCs, no abends, no IKF9xx), never JCL acceptance.
- Job cards: `MSGCLASS=A`; JCL ends by col 71. Jobs that write datasets code `USER=HERC02` on its own card; never `PASSWORD=`. Synthetic data only. No passwords in files or logs.
- Expected test results are derived by hand from the spec, never copied from program output.
- Hercules is loopback-only (D-006). Start MVS only via `scripts/ipl.py` (tmux console channel); `status.py` exit 2 = exposure regression.
- Reports: one `SYSOUT=Z` DD per job, captured exactly. TSO password: macOS Keychain only.
- No git push without approval.
