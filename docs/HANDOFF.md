# Handoff — 2026-12-30

Current state only; history is in JOURNAL.md and git. Prerequisites and quick start: README.md. Evidence paths under
`results/` exist only on this Mac.

## State
- All phases A-I are done (PLAN.md). Improvement plans 01-19 are accepted and pushed; 01-18 are installed on the normal MVS, 19 changes nothing there. Next: plan 19A (first .NET code), only after the user's approval.
- Last complete acceptance suite: 50 suites at 828d917 (results/acceptance/20261230-225216): 42 MVS suites (11 of them workflow cases of the online contract), six modern
  with 19/19 cases, 189 unit tests and the analysis check. The evaluation tasks T01, T02, T05, T10 were validated at ccd5800/5fb5819, before the later cases existed.
- Release manifest: docs/releases/2026-12-30-plan-19.json (reference for the .NET version; the one before: 2026-12-30.json); `uv run scripts/offline.py` checks both without MVS.
- Contract for the .NET version: modernization/online/CONTRACT.md, cases tests/equivalence/v1, runner scripts/equivalence.py (D-040).
- Open for the user (D-032): transfers confirmed in the last 10 seconds before a crash can be lost; a shorter disk interval is a Hercules configuration change.
- Open for the user (D-033): the roles keep users of the screens apart, but a TSO user can get around them; real protection is a RAKF configuration change.
- MVS runs in tmux session `mvs` (started by scripts/ipl.py; panel: `tmux attach -t mvs`, detach Ctrl-b d).
- Security: every Hercules listener on 127.0.0.1 (`status.py` audits it); HTTP console and Hercules TCP/IP off. The
  changes are in TK5 local hooks only: `local_conf/01` (original: `01.orig-20261228`), `tk5.parm`, `tk5_lab.cnf`,
  `local_scripts/SCR101A_lab`. They are not in this repo, but they are in the backup below.
- Backup to restore from: `~/mainframe/backups/tk5-20261230-103214.tar.gz` (cold, with KICKS and the pilot; restored, started and
  tested on 2026-12-30). Procedure: RUNBOOK, Backup. Older archives predate KICKS or the hardening.
- Improvement plans (docs/reviews/, index 00): work in order, one plan at a time, evidence in docs/reviews/evidence/. Plan 19A and later need
  their own approval.
- Tests run on three staging copies (D-024): `scripts/staging.py`, `scripts/acceptance.py`. The normal MVS holds the demonstration data;
  reset and test commands refuse there without `--confirm`.

## Where things are
- Banking batch: docs/banking/ (requirements, architecture), `scripts/bank.py`; restart and guards D-016, D-017.
- Tests: `scripts/banktest.py` (MVS), `--impl NAME` (local); golden masters D-018, procedure in RUNBOOK.
- Legacy analysis: `scripts/analyse.py --check`; interpretations must point at generated facts.
- Modern versions: modernization/banking/ (CONTRACT.md, implementations.json, README.md with known differences).
- Capabilities: docs/CAPABILITIES.md, re-run with `scripts/probe.py`. It creates datasets, so it is not on the QA
  allowlist.
- QA reviews: docs/qa/ and JOURNAL.md.
- IBM CICS: investigated, not feasible at present (no legal media): docs/CICS-FEASIBILITY.md.
- Online banking options (INTERCOMM, KICKS, native TSO): KICKS proof of concept approved (D-022,
  docs/online/POC.md) and finished, see below; analysis: docs/TP-MONITOR-FEASIBILITY.md.

## Phase G (2026-12-29)
- `uv run scripts/evaluate.py run TASK --variant V [--model M]` / `validate [TASK...]` / `probe` / `report`; method,
  threat model (D-020) and limits: evaluation/README.md. 10 tasks (T01, T02, T05, T10 use MVS); variants noop, oracle,
  adversary (scripted), single, director, director-skills, director-skills-qa; budget 5 USD per run.
- Runs: sandbox ~/mainframe/eval-sandboxes/<run>, evidence results/eval/<run>/. MVS tasks hold the experiment lock
  ~/mainframe/.locks/experiment.lock; every MVS tool waits for it.
- Commit first, then validate or probe: runs export the base commit (default HEAD), not the working tree.
- Runs use the claude.ai login, not ANTHROPIC_API_KEY (the environment is allowlisted).

## Online pilot on KICKS (2026-12-29)
- KICKS adopted for the laboratory (D-023), pushed. Operate it: docs/online/DEMO.md;
  results, limits and risks: docs/online/POC.md; installation: docs/online/INSTALL.md; QA: docs/qa/online-pilot-review.md.
- Final run at 1f9c598: online 104/104 (results/online/20261229-195831). Banking 12/12 (results/banktest/20261229-195132.json) and payroll 6/6
  (results/regression/20261229-195151.json) ran at 6cc7490; the core batch did not change after that.
- KICKS package: `~/mainframe/thirdparty/kicks-1.5.0/`. Backup from before the installation:
  `~/mainframe/backups/tk5-20261229-172903.tar.gz`.
- Tests log on as HERC01 and HERC02 (both in the Keychain) and reset the data of HERC02.OBANK.*. A session left over by a
  failed test: log on with `USERID RECONNECT`, end it with F3 and LOGOFF.

## Phase H (2026-12-29)
- Scope D-021 done: 8 runs (T02, T03, T06, T09 x single, director-skills-qa; Sonnet 5.6), all passed, 5.49 USD estimated
  including one failed pilot. Results and limits: evaluation/RESULTS.md. More runs need a new decision.

## Needs a human
- D-009: HTTPD abends S0C1 and FTPD ends at each IPL (no listener, harmless). Clean fix needs a STARTSTD edit.
- SYS1.DUMP datasets are full (IEA994E); clearing them needs an operator command.

## Open, low
- Banking: BKVAL total not reconciled; skipped business dates not detected; BKCOMIT does not check reconciliation; a
  day in progress cannot be abandoned; customer status X has no effect.
- Test edges not covered: CUSTOMER NOT FOUND, HIST(-n); the
  volume BKEXC/BKINT reports have no model-derived expected file; guard tests check exit codes only.
- An assembler skill was planned if IFOX00 worked (it does, CAPABILITIES.md) but was not built: no assembler
  program needed it.
- `ipl.py` has no `--confirm` flag; approval rests on the rules and the user-only skill.
- `tso.py run` types the password into the first screen containing "PASSWORD" (field is non-display). USS logon uses a
  fixed 0.5 s settle delay, not a handshake.
- HTTP console starts and stops within the same second while the config loads (no bind option in Hercules HTTP).
- Trailing blanks in report lines are not observable through the printer emulation. Read/report timeouts are 60 s.
- compare: MVS step elapsed is unknown (None) when the IEFACTRT box is not printed; CPU then comes from IEF374I.
- Shutdown, backup, restore and push are approved in advance for the improvement plans (user, 2026-12-30). Scan for secrets before a push.
