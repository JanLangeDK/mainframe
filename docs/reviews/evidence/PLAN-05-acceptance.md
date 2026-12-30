# Plan 05: a day is closed only when it is complete — accepted 2026-12-30

| Item | Value |
|---|---|
| Source | e4ce047 (programs, jobs, six modern versions), 26446a4 (golden masters), 39c1b8a (analysis refreshed; no program change) |
| MVS programs changed | BKORULE, BKCTL, BKCOMIT; rebuilt for the SYSCTL copybook: BKVAL and the online programs |
| Installed | staging copies a, b, c and the normal MVS (13:46; no day in progress there; no reset needed) |
| Approval | the user approved BR-O07, the replacement of post_once and the rule for later golden masters (D-027, D-028) on 2026-12-30 |

## What changed
- BKCOMIT refuses a day unless interest is done, BKREC passed, BKEXC printed and, at a month end, BKSTM passed (BR-O06, D-026).
- BKBKUP opens a day only when the last good validation is of the same date. BKSTM runs once, at a month end, after interest.
- Loading start data over the masters clears the reconciliation mark.
- A month end cannot be skipped (BR-O07, D-027).
- SYSCTL is rewritten in place; BKCOMIT changes it as its last action.

## Evidence
- `commit_gate`: fourteen refusals, one failed reconciliation, close after the restart, history copied once. `commit_restart`: BKCOMIT ends with SD37
  while copying, the day stays open, the repeated BKCOMIT gives 5,076 records without duplicates. `month_end`: three skipped month ends refused.
- Each mark missing alone, leap February and an empty SYSCTL: 5 of 5 as specified on MVS (plan-05-marks.txt; QA findings 2, 3 and 7).
- Demonstration (plan-05-demo.txt): early closes refused, proper chain, posted balances in c3270, 24 screens.
- Acceptance suite at 26446a4: 26/28 (results/acceptance/20261230-133450). All 20 MVS suites and all six modern versions passed. The two failures were
  the analysis check and the unit test of the same file: a program comment had been changed without refreshing analysis/. Refreshed in 39c1b8a,
  then both rerun and passed (143 unit tests). The complete suite was not repeated, because only that generated file and a document changed.
- Transfer demonstration on copy a: 27 screens as expected. Normal MVS after installation: 9 screens as expected.

## Golden masters
Replaced: post_once (the close now needs BKEXC; its seven earlier reports are identical). New: commit_gate, commit_restart, month_end.

## Independent QA
Plan: PASS WITH FINDINGS (docs/qa/plan-05-review.md), all handled. Golden masters: four accepted (docs/qa/plan-05-golden-review.md).
Accepted limits: a golden master shows that a job was refused, not why; the repair of lost history is a written procedure, not exercised;
two compensating balance errors still pass BKREC (plan 06).

## .NET readiness
PASS (QA): contract, fixtures and six versions agree, 16/16 cases each. Carried forward: closing a day is a decision on recorded results, bound
to the business date; a future service must refuse to close, not trust the caller's order.
