# Handoff — 2027-01-02

Current state only; history is in JOURNAL.md and git. Prerequisites and quick start: README.md. Evidence paths under
`results/` exist only on this Mac.

## State
- **Phase P** ([index](reviews/00-improvement-plan-index.md)): the control slices of plans 33 to 40 are accepted ([common acceptance](reviews/evidence/PHASE-P-common-acceptance.md), D-053 to D-055). **Measured so far: one block of plan 33 only; human baseline unavailable**; state and open trials: [AI-NATIVE-PROCESS-RESEARCH.md](AI-NATIVE-PROCESS-RESEARCH.md). Show it: `control` and `show` of `scripts/process.py`, `decisions.py`, `knowledge.py`, `autonomy.py`, `month.py`, `skills.py`, `economics.py`, `improvement.py`.
- Plan 33, block 1 was run with the owner's approval (4 runs, 0.31 USD): all right in both arms, so the task is too easy to compare them (evaluation/process/RESULTS.md; the owner confirmed the 15 matches). A harder task is ready as protocol version 3 (evaluation/process/harder, docs/qa/plan-33-harder-review.md); its difficulty was tried with the owner's approval (2 runs, 0.50 USD): 38 of 44, "fits" by the rule, but both arms made the same three mistakes and none in calculating. The owner chose a version 4 with more points that are open without a hint; tried with an approval (0.49 USD): 26 of 44, "fits", but again exactly the same mistakes in both arms. **The owner closed plan 33: no difference shown, the full comparison was not run** (RESULTS.md, D-057). 8 paid runs, 1.31 USD; every approval is used up. An untested idea for later: a step that only lists wordings with two readings. Also open: the policy of plan 36.
- Seen once on staging copy a: a KICKS session hung when it was left, cause unknown; how to end it: RUNBOOK.
- All phases A-I are done (PLAN.md). Improvement plans 01-23 are accepted; 01-18 are installed on the normal MVS, 19 to 23 change nothing there. All 26 original packages are accepted. Phase O: plans 24 to 29 are accepted (evidence/PLAN-29-acceptance.md), 30 is closed as inconclusive after block 1 (evidence/PLAN-30-acceptance.md), 31 and 32 are accepted (evidence/PLAN-31-acceptance.md, PLAN-32-acceptance.md; report: BLIND-MODERNIZATION.md): [follow-up findings](reviews/2026-12-31-follow-up-findings-blind-legacy-modernization.md), [roadmap](reviews/00-improvement-plan-index.md). No plan is in execution. Earlier possible next steps remain in BLIND-MODERNIZATION.md, Still open. New approvals needed for implementation/disruptive actions/paid experiments. No change to either accepted bank.
- Paid trials: plan 23 (six runs) and plan 30 block 1 (four runs and a grader, 3.50 USD; approval used up), results in evaluation/RESULTS.md, rules of the series in evaluation/TRIALS-PLAN-30.md.
- Blind experiments: `scripts/blind.py`, method and limits in evaluation/blind/README.md. One paid discovery run was made and scored (evaluation/blind/RESULTS.md); its approval is used up. Private folder `~/mainframe/evaluator-private`: never show or publish its content.
- Normal MVS: the batch test data (HERC02.BANK.*) was reset on 2027-01-01 with the owner's approval after the incident of D-048: start data loaded, no day completed or in progress. The online bank (HERC02.OBANK.*) was not touched.
- Last complete acceptance suite: 7d07539, 53 of 53 (results/acceptance/20270102-161139). Copy c had the disk setting (D-051), copy b the access rules (D-052); the two together were not tested by a suite, only by read-only checks on the normal MVS. The evaluation tasks were validated on 2027-01-01 (T10 is retired).
- Release manifest: docs/releases/2026-12-31-dotnet-bank.json; `uv run scripts/offline.py` checks all manifests without MVS.
- The .NET online bank: modernization/online (README.md, DEMO.md, CONTRACT.md); compared with MVS: docs/online/COMPARISON.md. Its data: `~/Library/Application Support/mainframe-lab-bank`, made at the first start.
- Not built, the owner's decision: a button in the browser that starts a business day (a new right, D-038).
- Disk setting of Hercules (D-051, 2027-01-01): active on the normal MVS and on staging copy c; copies a and b still have the old one. Confirmed transfers survive a crash of Hercules after about 2 seconds. Not tested: power failure of the Mac.
- Newest backup: `~/mainframe/backups/tk5-20270101-145913.tar.gz` (RUNBOOK, Backup).
- Access rules for the online bank's files (D-052): active on the normal MVS since 2027-01-01 and on staging copy b; copies a and c still have the old ones. They do not enforce the roles of D-033 against somebody who has the password of HERC02.
- MVS runs in tmux session `mvs` (started by scripts/ipl.py; panel: `tmux attach -t mvs`, detach Ctrl-b d).
- Security: every Hercules listener on 127.0.0.1 (`status.py` audits it); HTTP console and Hercules TCP/IP off. The
  changes are in TK5 local hooks only: `local_conf/01` (original: `01.orig-20261228`), `tk5.parm`, `tk5_lab.cnf`,
  `local_scripts/SCR101A_lab`. They are not in this repo, but they are in the backup below.
- Backup to restore from: `~/mainframe/backups/tk5-20261230-103214.tar.gz` (cold, with KICKS and the pilot; restored, started and
  tested on 2026-12-30). Procedure: RUNBOOK, Backup. Older archives predate KICKS or the hardening.
- Improvement plans (docs/reviews/, index 00): evidence in docs/reviews/evidence/.
- Tests run on three staging copies (D-024): `scripts/staging.py`, `scripts/acceptance.py`. The normal MVS holds the demonstration data;
  reset and test commands refuse there without `--confirm`.

## Where things are
- Commit ids cited in documents up to plan 32 are old ones (history rewritten on 2026-12-31 and 2027-01-01): docs/COMMIT-IDS.md gives the new ones.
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
  threat model (D-020) and limits: evaluation/README.md. 12 tasks (T01, T02, T05 use MVS, T10 is retired); variants noop, oracle,
  adversary (scripted), single, director, director-qa, director-skills, director-skills-qa; budget 5 USD per run.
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
