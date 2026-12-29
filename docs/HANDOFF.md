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
- Untested and needed for Phase C: COBOL sequential read and random WRITE (insert) on a KSDS.
- probe.py creates catalogued datasets, so it is not in the QA allowlist; QA reviews probe evidence instead.
- SYS1.DUMP datasets are full (lab job 97, IEF174I); clearing them needs an approved operator command.

## Open (low / needs human)
- `tso.py run` types the password into the first screen containing "PASSWORD" (field is non-display).
- HTTPD abends S0C1 / FTPD ends at each IPL (no listener). Clean fix D-009 needs approval (HERC01 password is set).
- HTTP console starts and stops within the same second while the config loads (no bind option in Hercules HTTP).
- Trailing blanks in report lines are not observable through the printer emulation.
- Read/report timeouts are fixed at 60 s.
- No git push has been done.
- compare: MVS step elapsed is unknown (None) when the IEFACTRT box is not printed; CPU then comes from IEF374I.
