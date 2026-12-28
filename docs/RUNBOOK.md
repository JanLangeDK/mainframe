# Runbook

Paths: MVS `~/mainframe/tk5/mvs-tk5` · printer `prt/prt00e.txt` (PRINTER1, class A) · MVS hardcopy `log/hardcopy.log`
(rewritten each IPL) · backups `~/mainframe/backups/`.

## Status
`uv run scripts/status.py` — process, ports, exposed listeners, `D A,L`. Console queries: `uv run scripts/console.py "/d ts,l"`,
`"/$DU,PRT1"`, `"devlist 00C"`. Non-display commands are refused unless `--force` (human approval).

## Start / IPL  (approval required)
`uv run scripts/ipl.py` → runs `mvs_arm64` (Homebrew Hercules, `scripts/ipl.rc`) in tmux session `mvs`; waits for
`system initialization complete`. Panel: `tmux attach -t mvs`. Manual alternative: `cd ~/mainframe/tk5/mvs-tk5 && ./mvs_arm64`.
Status: ipl.py refusal path tested; actual IPL through ipl.py **not yet exercised** (needs a shutdown first).

## Graceful shutdown  (approval required)
`uv run scripts/shutdown.py --confirm` → refuses if TSO users are logged on (unless `--allow-tso-users`), then issues
Hercules `script scripts/shutdown` (TK5 sequence: `F BSPPILOT,SHUTNOW` → `$PJES2` → `Z EOD` → `QUIESCE` → stopall/sysclear/quit,
driven by HAO rules). Waits for the process to exit; never kills it.
Manual (TK5 manual §11): TSO `SHUTDOWN` as HERC01/HERC02, or the console commands above in order.
Status: refusal paths tested; live shutdown **not yet exercised**.

## Backup / recovery  (approval required for restore)
Cold only (Hercules stopped; cckd DASD with fsync=0 is not consistent while running).
`backup.py create` → tar.gz of dasd/, conf/, local_conf/, scripts/, local_scripts/, unattended/, mvs_arm64 + .sha256.
`backup.py verify ARCHIVE`; `backup.py restore ARCHIVE --confirm` moves current files to `pre-restore-<ts>/` first.
Status: refusal path tested; create/restore **not yet exercised** (requires shutdown).

## TSO
Users (TK5 defaults, see TK5 manual): HERC01/HERC02 privileged, HERC03/HERC04 regular. Passwords are not stored here.
Automation uses HERC02 (HERC01 is typically the interactive user). Store password once:
`security add-generic-password -s mainframe-lab-tso -a HERC02 -w`.
Logon flow (verified): connect → keyboard locked on Hercules logo → `Clear` makes VTAM send USS screen → `Logon ===>` row 22.
Disconnecting mid-logon leaves `IKT108I ... WAITING FOR RECONNECT` (times out).

## Troubleshooting
- Job "timeout": check `/d a,l`, `/$DU,PRT1` (PRINTER1 must be class A, started), `/$DQ`.
- `IEF452I JOB NOT RUN - JCL ERROR`: read the JCL listing + IEFC messages in the evidence file.
- RC=0 but no output: look for `IKF999I` (missing DD). Parser flags it as failure.

## Network exposure (finding, unresolved)
Hercules binds 35 listeners to `*` (all interfaces) incl. 3270, 3505, 8038 (HTTP console, **no auth**), 8080/2121 (MVS HTTPD/FTPD).
macOS firewall is off. See DECISIONS.md D-006 for the proposed fix (needs approval + restart).
