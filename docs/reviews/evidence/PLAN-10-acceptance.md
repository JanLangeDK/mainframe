# Plan 10: online roles, authorization and request ownership — accepted 2026-12-30

| Item | Value |
|---|---|
| Source | 743406b; test corrections fe91a0c, 2de2d10 |
| MVS programs | new: OBAUTH, OBACCS; changed: OBMENU, OBINQ, OBXFR, OBLIST; new file ACCESS, new job OBACCES |
| Installed | staging copies a, b, c and the normal MVS |
| Approval | the user, 2026-12-30: roles and assigned accounts as in D-033 |

## Criteria
| Criterion | Result |
|---|---|
| Permitted actions work for both users; everything else is refused on MVS, nothing changes | inquiry, debit, another user's request and unused number, user without rights by menu and by typed transaction; list of requests and last number unchanged. 35 checks: plan-10-access.txt |
| Retry and recovery of an unclear outcome for the authorized user | cancel, crash, full file and control record scenarios with these programs; supervisor finishes a teller's number |
| Concurrency and the full demonstration | two users at once pass; transfer demonstration 27 screens as expected |

**Limits the user should know (D-033):** this keeps users of the screens apart. A TSO user who wants to get around it can: the datasets belong to HERC02, the access
list is allocated by the user's own session, and the KICKS debugger shows records. Closing that needs a change of the RAKF security configuration.

## Evidence
- Acceptance suite at 743406b: 33 of 34 (results/acceptance/20261230-164315). The one failure was a new check that read the wrong column of a list;
  corrected, the suite passed at 2de2d10 (results/acceptance/20261230-170624). No program changed in between.
- Recovery: all eight scenarios pass with the programs of this plan. One run of the crash during a batch day failed first: the crash had also undone the
  opening of the day, which the test did not expect; it now follows the RUNBOOK and met that case again (17 of 17).
- A crash can leave a number without its transfer, although the teller saw RECORDED. The RUNBOOK now says how to recognise and finish it.

## Independent QA
Two rounds, PASS WITH FINDINGS, no high finding open: docs/qa/plan-10-review.md.

## .NET readiness
PASS. The batch contract is unchanged; all six modern versions pass their 19 cases. New for the online part: roles, ownership and refusals in tests/online/access.json,
status I in docs/online/STATUS.md. Not to be copied: identity from the TSO logon and the limits above.
