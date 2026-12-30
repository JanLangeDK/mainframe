# Plan 12: customer search and account selection — accepted 2026-12-30

| Item | Value |
|---|---|
| Source | programs 1c17410; tools e7da744; corrected tests 0e1edf8 (run as 1061367, same content) |
| MVS programs | new: OBCUS, map OBSCUS (transaction OBCU, menu option 4), job OBCUSIN, file CUSTONL; changed: OBMENU, OBINQ, OBVIEW, OBDONE |
| Installed | staging copies a, b, c and the normal MVS |
| Decision | D-035 |

## Criteria
| Criterion | Result |
|---|---|
| Find a customer, see permitted accounts, open the inquiry; invalid or unauthorized selection rejected | scenario `customer`: every case of tests/online/customers.json, for a teller, a supervisor and a user without rights |
| Balances and transfers unchanged; programs run on MVS | 26 build jobs OK; suite and demonstration as before |

## Evidence
- Acceptance suite at e7da744: 34 of 35 (results/acceptance/20261230-183031). The one failure, `refresh`, was a fault of the test: an earlier stop had completed the
  customer copy that a later stop expected to be incomplete. The reviewer confirmed this from the job outputs. Corrected and repeated with `customer`: 135 of 135 checks (plan-12-customer-refresh.txt).
- Demonstration on copy a: 27 screens as expected (`smoke.py --transfer`).
- Slowest case, 1,000 accounts with the customer changing at every one: teller 1.8 s, supervisor 0.5 s (KICKS allows 5 s). With one account more a search that must
  read all is refused.
- An incomplete customer copy keeps the screens closed (OBVIEW, RC 16).

## Independent QA
docs/qa/plan-12-review.md, two rounds, passed with findings. All are fixed except one: the pictures in docs/online/screens show the menu of before plan 12. They
are renewed with the demonstration of plan 16.

## .NET readiness
PASS. The batch contract is unchanged; six modern versions pass their 19 cases. To carry over: the rules and cases of tests/online/customers.json, above all that a
search tells a teller nothing about customers he may not see, not even by its duration. Not to be copied: the copy CUSTONL and the limit of 1,000 accounts; both
are limits of this platform.
