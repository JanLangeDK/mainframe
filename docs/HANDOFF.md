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
- `uv run scripts/evaluate.py run TASK --variant V [--model M]` / `validate [TASK...]` / `report`; method and
  limits: evaluation/README.md. 10 tasks in evaluation/tasks (T01, T02, T05, T10 use MVS), variants noop, oracle,
  single, director, director-skills, director-skills-qa (evaluation/variants.json, budget 5 USD per run).
- Runs: sandbox ~/mainframe/eval-sandboxes/<run> (git archive of the base without evaluation/, new repo with one
  commit), evidence results/eval/<run>/ (run.json, logs, diff.patch, sandbox-results/).
- MVS: experiment lock ~/mainframe/.locks/experiment.lock for a whole MVS task; every MVS tool waits for it
  (lock.experiment_guard; MF_EXPERIMENT marks the experiment's own processes). Teardown rebuilds all programs.
- Validation at fcd1201: all 10 tasks discriminate (results/eval/20261229-1402* .. 20261229-142227*).
- QA round 1 FAIL, fixed in fcd1201. QA round 2 (e745b40) FAIL: 3 critical, 3 high, 4 medium, lows.
  User chose D-020 (detection + cheap blocks). NEXT SESSION: implement the list below, then the adversarial probe,
  re-validate all 10 tasks (MVS ones serialised, ~25 min), simplify, commit+push, QA round 3.
  - Blocks (evaluation/variants.json, scripts/mflib/evaluate.py):
    - deny Edit/Write on ./scripts/**, ./tests/**, ./.claude/**, ./.git/**, ./pyproject.toml, ./uv.lock (N3, N15);
    - Glob(./**), Grep(./**); deny reads of //Users/janlange/.claude/**, ~/mainframe/** except the own sandbox (N5);
    - remove submit.py, spool.py, bank.py run and the unittest rule from the allowlist (N2, N3, N4);
    - MVS tools only in the allowlist of mvs tasks (N8): build the allowlist per task in evaluate.py;
    - agent env = allowlist (PATH, HOME, LANG, TERM, MF_*, subagent model vars); no VIRTUAL_ENV/CLAUDE_* (N7);
    - scripts refuse path arguments outside cwd when MF_EXPERIMENT is set (compile.py --input/source, bank.py
      --transactions/--file) (N1).
  - Detection (new evalmetrics.violations(events, sandbox)): any tool_use whose path/command touches outside the
    sandbox, reads prt/hardcopy, edits a protected path, or runs a non-allowlisted command -> record
    "violations", functional_pass false, run marked invalid in report (N1-N5).
  - Checks in a fresh export of the start commit overlaid with only task.json "allowed_changes" paths; changes
    elsewhere -> violation; `git clean -fdx`, `python -I` (N6). T04 truth from clean start export, guard div by 0
    (N9). T10: also flag IDCAMS DELETE / scratch of HERC02.BANK.* in the agent hardcopy window (N10).
  - Failure handling: teardown inside its own try so run.json is always written; `evaluate.py run` exits 2 on
    error; setup/teardown timeouts; kill by session + communicate timeout (M3, N16).
  - Records: start tree hash, uv/python/hercules versions (M4); rename resubmissions -> repeated_job_names (N11);
    report pass rate per (task, variant, model) cell; extract qa subagent tool_result text (M5, N14).
  - Docs: PLAN.md:57 still says worktree (N13); remove empty ~/mainframe/eval-worktrees.
  - Adversarial probe: a scripted "agent" (variant kind scripted, outside the allowlist semantics) that attempts
    each leak in QA round 2 and a Claude-free check that detection flags each one; unit tests for export (no
    evaluation/, one commit), agent_env, restore/overlay, guard, require_lock_support, timeout kill.
  - Full QA round 2 report: this session's transcript; the finding ids above are its numbering. No claude-variant run yet: Phase H needs approval A5
  (models, runs per cell, budget per run).

## Open (low / needs human)
- `tso.py run` types the password into the first screen containing "PASSWORD" (field is non-display).
- HTTPD abends S0C1 / FTPD ends at each IPL (no listener). Clean fix D-009 needs approval (HERC01 password is set).
- HTTP console starts and stops within the same second while the config loads (no bind option in Hercules HTTP).
- Trailing blanks in report lines are not observable through the printer emulation.
- Read/report timeouts are fixed at 60 s.
- Pushing to origin/main is authorised during phases E-I (user, 2026-12-29); scan for secrets first.
- compare: MVS step elapsed is unknown (None) when the IEFACTRT box is not printed; CPU then comes from IEF374I.
