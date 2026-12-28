# Handoff — 2026-12-28

## State
- MVS up (Hercules pid in your terminal ttys000). HERC01 logged on interactively.
- Repo built, **not committed** (awaiting approval). Unit tests 11/11; MVS regression 5/5 (results/regression/20261228-234839.json).
- PAYROLL compiled/linked/run on MVS (COB RC4 with 3 baselined warnings, LKED 0, GO 0). Modern Python byte-identical on 5 cases + 2k/5k/20k volume.
- Independent QA (general-purpose agent following .claude/agents/qa.md — project agents load next session): **PASS WITH FINDINGS**.

## QA findings
Fixed: trailing empty input cards were dropped (cobol.py); new compiler diagnostics now fail regression (`allowed_warnings` in case.json).
Open:
- report.extract stops at first `END OF REPORT` and drops blank lines / trailing spaces → extra trailing output or wrong record length could pass.
- find_job takes first same-name job after offset (a stale timed-out job could be picked up); 8-char job names can collide.
- Coverage gaps: multi-rule failures, signs/lowercase/embedded spaces in salary, partly blank ID, short lines, no S0C7-on-bad-data negative test.

## Pending human decisions
1. Listener hardening (DECISIONS D-006): 35 listeners on all interfaces, HTTP console 8038 without auth, firewall off.
2. Approve one shutdown → cold backup → IPL cycle to exercise shutdown.py / backup.py / ipl.py.
3. Store HERC02 password in Keychain to live-test tso.py run.
4. Approve initial git commit (no push).
