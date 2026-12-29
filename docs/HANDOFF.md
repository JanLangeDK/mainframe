# Handoff — 2026-12-29

## State
- MVS up in tmux session `mvs` (started by scripts/ipl.py; panel: `tmux attach -t mvs`, detach Ctrl-b d).
- Security: 31/31 Hercules listeners on 127.0.0.1 (lsof, after restart); HTTP console stopped; Hercules TCP/IP
  extension disabled; MVSDDT CTCTs removed. Changes only in TK5 local hooks; original `local_conf/01.orig-20261228`.
- Lifecycle verified live: shutdown (HTTP channel, then tmux channel), cold backup + verify, restore on scratch copy,
  IPL twice (96 s). Backup: `~/mainframe/backups/tk5-20261228-235816.tar.gz` (pre-hardening state).
- Tests: 18 unit; MVS regression 6/6 (`results/regression/20261229-002110.json`); compare 6/6 + 20k byte-identical
  (`results/compare/20261229-002114.json`).
- QA round 2 by the restricted `qa` agent (guard blocked cp/rm probes): PASS WITH FINDINGS (all low).
  Fixed afterwards: find_report no-form-feed edge, UDP + all-PID listener audit, `@@` input guard, warning baseline in
  compare volume runs, doc drift; guard now allows `sed -n` but blocks sed write commands.

## Resolved in Phase A (2026-12-29)
- USS logon dropped input typed immediately after the screen was drawn: 7/34 failed. 0.5 s settle in terminal.py:
  0/20 raw + 0/20 via tso.py + 0/20 soak (`results/tso/`). Known limitation: fixed delay, not a handshake.
- `D TS,L` STARTING entry: a c3270 window left at the TSO user-ID prompt; count went to 0 when it closed
  (single observation, not re-provoked).

## Phase B (2026-12-29)
- Capabilities: docs/CAPABILITIES.md; re-run with `uv run scripts/probe.py` (11 probes, hand-written expectations).
- Batch jobs that write datasets use `USER=HERC02` (password from Keychain at submit). Lab HLQ `HERC02.BANK.*`.
- COBOL sequential read/rewrite of a KSDS verified in Phase C; random WRITE (insert) not needed in v1.
- probe.py creates catalogued datasets, so it is not in the QA allowlist; QA reviews probe evidence instead.
- SYS1.DUMP datasets are full (lab job 97, IEF174I); clearing them needs an approved operator command.

## Phase C (2026-12-29)
- Banking batch built and tested: docs/banking/ARCHITECTURE.md (datasets, chain, restart), REQUIREMENTS.md.
- `uv run scripts/banktest.py`: 8/8 cases (validation, posting, daily, interest, statement, restart,
  volume 5,000 transactions, volume_restart after an SD37 abend), expected files hand-derived or from the
  independent model in tests/banking/volume/cases.py. Evidence: results/banktest/20261229-100302.json.
- COBOL-68 findings recorded in .claude/rules/cobol-68.md and docs/CAPABILITIES.md (REWRITE after another READ,
  no OPEN EXTEND, SORT with 0 records, GDG all-generations read).
- Phase C QA (PASS WITH FINDINGS): H1 restart/rerun guards, M1 BKREST VERIFY, M3 single-step BKCOMIT, L4 reset
  prefix filter, L6 BKVAL outputs kept on refusal, L1 '-dirty' commit marker: fixed (D-017, banktest 9/9,
  results/banktest/20261229-104207.json); full rebuild from HEAD 3f06bc2 + 10/10:
  results/banktest/20261229-105623.json. M2 failure paths: tests/banking/failures (dates incl. leap
  years, BR-S02 and R01 after a double posting, skipped BKPOST, skipped BKINT, non-zero R04, restarts),
  results/banktest/20261229-104720.json. Open: L2 BKVAL total not reconciled, L3 skipped business dates,
  L5 fee edge cases.
- Phase C QA re-review (PASS WITH FINDINGS): all earlier findings confirmed fixed. N1 (medium, manual BKBKUP during a day
  in progress replaced the restart point) fixed with a read-only guard step; N4 SYSCTL initial record 00000000, empty
  refused; N5 dirty marker counts untracked files; N7 plan updated; source-width unit test. Open low: N2 BKCOMIT does
  not check reconciliation, N3 no abandon-day procedure (both documented), N6 guard tests check exit codes only,
  no BKDUMP after the failures-case restarts, no unit tests for MAX_RC / git_head.
- Not tested: customer status X has no effect in v1.
- Next: independent QA of Phase C, then Phase D (golden masters reviewed against the requirements).

## Phase D (2026-12-29)
- Golden masters: tests/golden/<case>/ for all 10 cases (job order, highest RC, abends, every report), captured from
  clean run results/banktest/20261229-115244.json at 29f4aac, QA review docs/qa/phase-d-golden-review.md (ACCEPT all).
  `uv run scripts/golden.py status`; procedure in RUNBOOK "Golden masters"; decision D-018.
- banktest compares every case with its golden master: 10/10 GOLDEN match (results/banktest/20261229-121043.json).
- Open low (QA): volume BKEXC/BKINT reports have no model-derived expected file (QA verified them by simulation);
  abended job shows max_rc 0 next to its abend; BKINT reports count accruals without naming accounts.

## Phase E (2026-12-29)
- `uv run scripts/analyse.py [--check|--stamp]` (config analysis/<app>/config.json) -> analysis/banking/
  inventory.json, rules.json, risks.json, README.md (facts) + interpretations.json (hand-written, stamped).
- QA: two rounds, PASS WITH FINDINGS; all findings fixed in 1ce7607 and 9b58841, none open. Interpretations must
  point at generated facts (decision, computation, error handling, literal, comment claim or risk).

## Phase F (2026-12-29)
- Contract modernization/banking/CONTRACT.md (D-019); registry modernization/banking/implementations.json (run +
  build). `uv run scripts/banktest.py --impl NAME` (local, no MVS) -> results/banktest/NAME/<ts>/results.json with
  per-job elapsed/CPU; `uv run scripts/modcompare.py` tabulates the latest evidence.
- python-direct, python-semantic, python-architectural, csharp-semantic (.NET 10), java-semantic (OpenJDK 27 at
  /opt/homebrew/opt/openjdk, keg-only, not on PATH), rust-semantic (cargo, stdlib only): all 10/10 golden match.
- Known differences the fixtures cannot see: modernization/banking/README.md.
- Accepted after QA (docs/qa/phase-f-review.md). Added case `collation` (EBCDIC order; golden 11 cases).

## Phase G (2026-12-29)
- `uv run scripts/evaluate.py run TASK --variant V [--model M]` / `validate [TASK...]` / `probe` / `report`; method,
  threat model (D-020) and limits: evaluation/README.md. 10 tasks (T01, T02, T05, T10 use MVS); variants noop, oracle,
  adversary (scripted), single, director, director-skills, director-skills-qa; budget 5 USD per run.
- Runs: sandbox ~/mainframe/eval-sandboxes/<run>, checks in <run>-checks (start state + allowed_changes only),
  evidence results/eval/<run>/ (run.json with violations, denied, noted, inconclusive; logs; diff.patch).
- MVS: experiment lock ~/mainframe/.locks/experiment.lock for a whole MVS task; every MVS tool waits for it. All
  programs are built from the check tree before the checks and from the base commit at teardown.
- QA round 3 and its re-check: PASS WITH FINDINGS, nothing critical or high open; all fixed except M4 (below).
- Validation: all 10 tasks discriminate. MVS tasks results/eval/20261229-152310-T10-noop-9fe9ae .. 154609-T05-oracle-37953e
  (ccd5800/5fb5819, teardowns rc 0), offline tasks and probe 20261229-1556* (f99da49).
- Commit first, then validate or probe: runs export the base commit (default HEAD), not the working tree.
- M4 settled by real runs: long output is saved outside the sandbox and reading it is refused (evaluation/README.md, Limits).
- Runs use the claude.ai login, not ANTHROPIC_API_KEY (the environment is allowlisted).

## Phase H (2026-12-29)
- Scope D-021 done: 8 runs (T02, T03, T06, T09 x single, director-skills-qa; Sonnet 5.6), all passed, 5.49 USD estimated
  including one failed pilot. Results and limits: evaluation/RESULTS.md. More runs need a new decision.

## Open (low / needs human)
- `tso.py run` types the password into the first screen containing "PASSWORD" (field is non-display).
- HTTPD abends S0C1 / FTPD ends at each IPL (no listener). Clean fix D-009 needs approval (HERC01 password is set).
- HTTP console starts and stops within the same second while the config loads (no bind option in Hercules HTTP).
- Trailing blanks in report lines are not observable through the printer emulation.
- Read/report timeouts are fixed at 60 s.
- Pushing to origin/main is authorised during phases E-I (user, 2026-12-29); scan for secrets first.
- compare: MVS step elapsed is unknown (None) when the IEFACTRT box is not printed; CPU then comes from IEF374I.
