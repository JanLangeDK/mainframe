# Plan

| Phase | Acceptance criteria | Status |
|---|---|---|
| 1 Discovery | Health, compiler, procs, reader, printers, console, shutdown, s3270, listeners documented from docs + runtime | Done |
| 2 Repository | Structure, CLAUDE.md, README, .gitignore excluding DASD/credentials/results | Done (commit 0117956) |
| 3 Agents | 6 agents; QA without write tools + Bash guard hook | Done; loaded and used in session |
| 4 Automation | All scripts with timeouts/exit codes; lifecycle exercised live | Done — IPL, shutdown, backup, restore (scratch) verified |
| 5 Skills | 12 skills; ipl/shutdown user-invoked only | Done; all script references resolve |
| 6 Payroll | Compiled + run on MVS, hand-derived cases, suite can fail, QA verified | Done — 6 cases, mutants fail |
| 7 Modernization | Byte-identical; CPU vs elapsed separated | Done |
| S Security | No non-loopback listener; verified by lsof after restart | Done — 31/31 loopback |

## Next (needs human input)
1. Store the HERC02 password in Keychain, then live-test `tso.py run` (logon path still unexercised).
2. Approve D-009 (edit SYS1.PARMLIB(STARTSTD) with an authorised job) to stop FTPD/HTTPD start-up abends.
3. Change TK5 default passwords (publicly documented).
