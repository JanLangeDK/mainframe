# Plan 07: recoverable online extraction — accepted 2026-12-30

| Item | Value |
|---|---|
| Source | 6b15b7d (program, scenario), 10787d5 (findings of the review); tested as c56a025, same programs and tests, before the rebase onto main |
| MVS programs changed | OBDAYCK; `scripts/obank.py` gives it the validated input |
| Installed | staging copies a, b, c and the normal MVS (14:55; no reset needed) |
| Approval | none needed: no new dataset, no configuration change, no golden master replaced |

## What changed
- BKBKUP opens an online day only if its validated input is exactly the requests the extract took, one to one and in order (D-030).
- An interrupted extract is repeated as a whole; it takes the same requests under the same ids.
- The extraction contract is written down for every later version: docs/online/EXTRACTION.md, test data tests/online/extract.json.

## Evidence
- Before the change (plan-07-before.txt): the day opened without its two requests. The later refusals in that run prove nothing, because the day was
  already open (QA M2).
- Scenario `extract` (plan-07-extract.txt): 35 of 35 on MVS. Two genuine failures (JCL error, abend SD37) and seven simulated leftovers, each refused
  with the id of the first difference; then each request posted once.
- Acceptance suite: 30 of 30 at c56a025 (results/acceptance/20261230-144249), the online suites `main`, `guards`, `concurrent` included.
- Demonstration: the same scenario works through 3270 sessions (two requests entered, extract interrupted, repeated, posted once). Transfer
  demonstration on copy a: 27 screens as expected. Normal MVS after installation: 9 screens as expected.

## Independent QA
PASS WITH FINDINGS (docs/qa/plan-07-review.md), all handled: M1 by the complete suite, M2 by checking message and id, M3 by the extraction contract,
L1 (a blank card hid the cards after it) in the program with its own test, the others in the documents and the unit test.
Accepted limits: an abend in the middle of the real TRANIN, a full TRANIN (documented in DEMO) and a crash of MVS are not tested.

## .NET readiness
PASS after closing the one blocker of the review (extraction mapping and machine-readable cases). Batch input is unchanged. A modern version may
take a request and write its input in one transaction; statuses, ids, dates and one result per request must stay.
