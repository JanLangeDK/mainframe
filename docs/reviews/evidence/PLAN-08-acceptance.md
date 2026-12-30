# Plan 08: coherent online status and balances — accepted 2026-12-30

| Item | Value |
|---|---|
| Source | 1c334fd |
| MVS programs | new: OBVIEW; changed: OBSTAT, OBEXTR, OBDAYCK, OBLIST, OBMENU, OBINQ, OBXFR, map OBSINQ, jobs OBDONE and OBVERFY (new) |
| Installed | staging copies a, b, c and the normal MVS (15:37; no reset needed) |
| Approval | none needed: no new dataset, no configuration change, no golden master replaced |

## What changed
- While OBDONE publishes results and balances, the online view is closed: no balance, status or new transfer (D-031). It opens only when the balances
  on line equal the master, record by record.
- Every balance names the business day it belongs to.
- The next day is neither extracted nor opened before the last one is published.
- OBVERFY repairs files that an abend or a cancelled session left open; it changes no record.

## Evidence
- Scenario `refresh` (plan-08-refresh.txt): 59/59 checks pass. OBDONE is stopped at five places, each checked by step and code; the view stays closed each time,
  a repeated OBDONE opens it, nothing is posted twice, both users continue.
- Acceptance suite: 31 of 31 at 1c334fd (results/acceptance/20261230-151536).
- Demonstration: the closed view, the repair and the posted balance are shown by the same scenario through 3270 sessions. Transfer demonstration on
  copy a: 27 screens as expected. Normal MVS after installation: 9 screens as expected.
- Not done: a run of the scenario against the old programs. The defect is described in the review (F03), not reproduced here.

## Independent QA
PASS WITH FINDINGS (docs/qa/plan-08-review.md). M1-M5 handled: checks read step, code and message; REFRESH and VIEW depend on VERIFY; the false label is
gone; the abend case is repaired by OBDONE alone; contract and test data written. L1, L2, L4, L6-L8 handled, L3 documented.
Accepted: typing the transaction OBXF directly while the view is closed shows a blank screen (L5); the menu explains it.

## .NET readiness
PASS after closing the blocker of the review: docs/online/STATUS.md with tests/online/refresh.json. Batch contracts are unchanged. A modern version can
publish in one transaction; the guarantees and the visible business day must stay.
