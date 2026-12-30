# Plan 06: reconciliation follows every transaction and account — accepted 2026-12-30

| Item | Value |
|---|---|
| Source | c21d37e and b84a69e (programs, jobs, six modern versions), 69cf37b (golden masters) |
| MVS programs | new: BKREXP, BKRACC; changed: BKREC |
| Installed | staging copies a, b, c and the normal MVS (14:39; no day in progress there, no reset needed) |
| Approval | replacement of golden masters: general rule D-028, approved by the user on 2026-12-30 |

## What changed
- BR-R05: every movement expected from the validated input and the rejects must be in the history, once and with the same content.
- BR-R06: every account is followed from the backup through its movements, fee and interest to the master.
- Two errors that cancel each other in the totals no longer pass. A failure gives RC 8, so BKCOMIT refuses to close the day (BR-O06).
- A passing report is unchanged; the new lines appear only on failure. Limits: D-029.

## Evidence
- Case `detail`: compensating errors on days 20270103 to 20270109, 13 reports, each refused for the intended reason.
- `tests/banking/detail/branches.py`: 14 of 14 branches that normal posting cannot produce (plan-06-branches.txt).
- Acceptance suite at 69cf37b: 29 of 29 (results/acceptance/20261230-142639).
- Demonstration (plan-06-demo.txt): a transfer of 100.00 posted as 200.00 is found, then corrected; 24 screens.
- Transfer demonstration on copy a: 27 screens as expected. Normal MVS after installation: 9 screens as expected.

## Golden masters
Replaced: failures, restart, commit_gate (the only differences are the new BR-R05 and BR-R06 lines). New: detail.

## Independent QA
Code: PASS WITH FINDINGS (docs/qa/plan-06-review.md), all handled. Golden masters: four accepted (docs/qa/plan-06-golden-review.md); its open
points N1 (untested branches) and N2 (complete suite with the final programs) are closed by the evidence above.

## .NET readiness
PASS (QA): contract, fixtures and six versions agree, 17/17 cases each; the condition of the review (M4, a duplicated reject missed by five versions, C# included) was fixed in b84a69e. Carried forward: reconcile by transaction and account, not only by totals.
