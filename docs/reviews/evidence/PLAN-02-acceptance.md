# Plan 02: safe reset and local security checks — accepted 2026-12-30

| Item | Value |
|---|---|
| Source | edf63cf, QA fixes c0f52ef (merged in b9b9597) |
| MVS programs, configuration, Keychain | not changed |
| Approvals | shutdown and restart of the normal MVS (standing, D-023) |

## What changed
- Reset, start-data jobs (`run OBINIT`, `run BKLOADM`) and tests are refused on the normal ports without `--confirm` (exit 5, no job sent). The
  ports decide, not `MF_HOME`, because the ports are where a job goes.
- `status.py` reports exit 2 when listeners cannot be inspected; before, an lsof failure counted as "0 exposed".
- Passwords on job cards and every password a script used are masked in job files, screens and console lines.

## Evidence
- Refusals on the normal MVS for bank.py, obank.py, banktest.py, onlinetest.py, smoke.py --transfer and obank.py run OBINIT: exit 5, 0 jobs sent.
- Four instances: 31 listeners each, all on loopback.
- Acceptance suite at edf63cf: 24/24 (results/acceptance/20261230-112114). Transfer demonstration on copy a: 27 screens as expected
  (results/staging-a/smoke/20261230-112821.txt). c0f52ef: 128 unit tests; full suite repeated with plan 03.

## Independent QA: PASS WITH FINDINGS (edf63cf)
Fixed in c0f52ef: start-data jobs bypassed the guard; an experiment variable allowed a reset of the demonstration data; a silent MVS hid an
exposed listener; a failed process search counted as "not running"; `PASSWORD=(OLD,NEW)` was masked only in part; the suite could
report success with suites missing.
Accepted limits: `submit.py` sends any JCL as it is. A password in a console line is masked only if this process used it or it follows PASSWORD=.

## .NET readiness
PASS (QA): no rule, record, report or batch contract changed; six modern versions 12/12.
