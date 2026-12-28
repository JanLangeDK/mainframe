# Plan

| Phase | Acceptance criteria | Status |
|---|---|---|
| 1 Discovery | Health, compiler, procs, reader protocol, printers, console, shutdown, s3270, listeners documented from local docs + runtime | **Done** (RUNBOOK, DECISIONS) |
| 2 Repository | Structure, CLAUDE.md, README, .gitignore excluding DASD/credentials/results | **Done** (not yet committed) |
| 3 Agents | director, mainframe-engineer, cobol-developer, automation-engineer, modernization-engineer, qa (no write tools + Bash guard) | **Done** |
| 4 Automation | status, ipl, shutdown, tso, submit, correlation, wait, spool, diagnostics, RC/abend parsing, compile, regression, backup; timeouts + exit codes | **Done**; live-tested except ipl/shutdown/backup actions and TSO logon (need approval / password) |
| 5 Skills | 12 skills invoking scripts; ipl/shutdown user-invoked only | **Done** |
| 6 Payroll | Compiled + executed on MVS, 5 hand-derived regression cases pass, suite proven able to fail, QA verified | **Done** — see HANDOFF for QA verdict |
| 7 Modernization | Same inputs/outputs, byte-identical, comparison of correctness/arithmetic/perf/maintainability/coverage | **Done** (modernization/payroll/COMPARISON.md) |

## Next (needs human approval)
1. Listener hardening (DECISIONS D-006) → restart → verify with status.py.
2. Exercise shutdown.py → backup.py create → ipl.py cycle once.
3. Store HERC02 password in Keychain → live-test tso.py run.
