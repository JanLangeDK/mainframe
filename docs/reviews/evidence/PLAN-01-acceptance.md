# Plan 01: recoverable KICKS baseline — accepted 2026-12-30

| Item | Value |
|---|---|
| Source | start 70667c9; rehearsal with e86891a plus uncommitted staging.py; suite at 8caf1b0; later: smoke.py, suite order in acceptance.py |
| MVS programs | not changed: load modules of 1f9c598 |
| Environment | Hercules 4.9.1.0-SDL, TK5 Update 6, KICKS 1.5.0 (XMI SHA-256 checked by `kicks.py verify`) |
| Approvals (user, 2026-12-30) | adopt KICKS (D-023), shutdown, backup, restore, restart, push |
| Backup | `tk5-20261230-103214.tar.gz`, 300 MB, SHA-256 9c7ef3c4ad38770271c3dfc2cdbb9022969ebc194aef9ae08bba60135bb5e3e9 |

## Rehearsal
1. Normal MVS shut down in 133 s; backup made and its checksum verified.
2. Restored to an empty separate directory. dasd, conf, local_conf, scripts, local_scripts and unattended were compared with the
   original file by file: identical.
3. Restored copy started in 96 s: 31 listeners, all on loopback. The process had 23 files open in the copy and none in the original.
4. `onlinetest.py main guards` on the copy: 97/97 (results/online/20261230-103421): inquiry, transfers, batch days, restart.
5. Copy shut down; normal MVS started in 96 s, 31 listeners on loopback, real c3270 session OK, its data not touched by any test.

## Deviations
- backup.py did not create the output directories Hercules needs, so a restore into an empty directory would not have started. Fixed, with
  offline tests (tests/unit/test_backup.py).
- More than planned: staging copies with their own ports (D-024) and `acceptance.py`. Reason: every later plan needs the full suite, which took
  20 minutes and reset the demonstration data.
- The hardening files are kept in `config/tk5-hardening/`; they contain no secrets.

## Acceptance suite (8caf1b0, three staging copies)
24/24 suites, 7 min 3 s, results/acceptance/20261230-105050: online main, guards, concurrent (104 checks); banking 12/12; payroll;
six modern versions 12/12 each; 113 unit tests; analysis check.

## .NET readiness
No change to business rules, records, reports or the batch contract. Carried forward: a restorable reference system and the demonstration
`scripts/smoke.py --transfer` (1500.00 - 100.50 = 1399.50; 25000.00 + 100.50 = 25100.50). All six modern versions pass.

## Demonstration
`uv run scripts/smoke.py` on the normal MVS (read-only); `uv run scripts/staging.py run smoke.py --transfer` on copy a. By hand: docs/online/DEMO.md.

## Risks left
- The restore was rehearsed on this Mac only; a new Mac also needs Hercules and c3270 from Homebrew.
- Backups are on the same disk as the system. Copy them elsewhere to survive a disk failure.
- Token use: not available to the agent.

## Independent QA: PASS WITH FINDINGS (qa agent, 7e20c18)
Backup checksum, 97 rehearsal checks, 24 suites and the balances were recomputed or read independently; no secrets; .NET gate PASS.
- Fixed in edf63cf: a Hercules not started by ipl.py was not seen by the backup, start and shutdown guards (regression of 8caf1b0); `MF_HOME` alone
  could bypass the new reset guard; staging backups shared the normal directory; copy c used ports macOS may hand out; `--only` typo passed;
  a wait without limit in smoke.py.
- Fixed: HANDOFF, plan status and this record.
- Open, low, older than this plan: the Hercules HTTP server starts and is stopped within the same second at each start. Changing that needs
  an approved configuration change.
- No saved output, seen in the session only: file-by-file comparison, open-file count, shutdown and start times.
