# Plan 13: deposits and withdrawals online — accepted 2026-12-30

| Item | Value |
|---|---|
| Source | 7797a96 |
| MVS programs | new: map OBSCSH (menu options 5 and 6), OBTYPE with job OBTYPE; changed: OBMENU, OBXFR, OBINQ, OBEXTR, OBSTAT, OBDAYCK, OBLIST, maps OBSINQ, OBSMENU, OBSRES, request layout PENDREC |
| Installed | staging copies a, b, c and the normal MVS |
| Decision | D-036 |

## Criteria
| Criterion | Result |
|---|---|
| Deposit and withdrawal pending before the batch, posted once, traceable when rejected; balances and reconciliation as derived by hand | scenario `cash` of `onlinetest.py`: deposit 100.00, withdrawal 25.00, one without funds, a request sent twice, abends before and after the write, posting stopped and restarted |
| All earlier regressions pass; no mixed record format | complete suite below. Requests recorded before this plan get their type once (OBTYPE); until then the extract refuses them. OBTYPE stopped halfway and repeated is tested |

## Evidence
- Acceptance suite at 7797a96: 36 suites, all passed (results/acceptance/20261230-190736).
- Recovery tests on copy c: scenarios `full` (request file full) and `control` (control record lost), 38 of 38 checks. The other six scenarios (cancel, crash) were last run with the programs of plans 10 and 11 and are repeated before plan 18 is accepted.
- Demonstration on copy a: 27 screens as expected (`smoke.py --transfer`).
- No golden master changed.

## Independent QA
docs/qa/plan-13-review.md, two rounds, passed with findings (all LOW). Both findings of the last round are fixed in 7797a96: OBTYPE stopped halfway is tested, and the
inquiry says that its pending amounts are the online requests only.

## .NET readiness
PASS. The batch contract is unchanged: deposits and withdrawals reach it as the transaction types it always had, and six modern versions pass their 19 cases. To
carry over: a request has a type, an owner and one identity, and is recorded once however often it is sent; the cases of scenario `cash`. Not to be copied: requests
without a type and the job OBTYPE, which exist only because records of before plan 13 exist.
