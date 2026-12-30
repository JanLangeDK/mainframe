# Plan 04: a day is posted once — accepted 2026-12-30

| Item | Value |
|---|---|
| Source | 10bc796 (programs, six modern versions), 624db84 (golden.py), e697177 (golden masters), clean run at 2e9d80a |
| MVS programs changed | BKORULE, BKCTL; rebuilt for the longer SYSCTL copybook: BKVAL, BKCOMIT and the online programs |
| Installed | staging copies a, b, c and the normal MVS (12:24; no day in progress there; no reset needed) |
| Approval | the user approved the removal of six golden masters on 2026-12-30 |

## What changed
- SYSCTL holds the stage of the day in progress (BR-O05, D-025). BKPOST runs only on an opened day, BKINT only on a posted one. The stage is
  recorded before the masters are touched and again after the step, so a day that stopped half-way can only go on with BKREST.
- A refused job ends RC 16 in its first step; nothing has been deleted or changed.

## Evidence
- Before: the old golden master of `restart` shows the double posting (27,750.00 instead of 27,650.00).
- New case `post_once`: nine refusals (before open, wrong date, repeated, after commit), result equal to one posting. `volume_restart`: a blind
  retry after an SD37 abend is refused, the restart gives the independently calculated balances of 200 accounts.
- Stages the cases do not reach (blank, INTEREST, RESTORE, empty SYSCTL): 10 of 10 refused on MVS (plan-04-stages.txt).
- Demonstration (plan-04-demo.txt): transfer 100.00, posted once, two repeats refused, 1,400.00 and 25,100.00 in c3270, 24 screens.
- Acceptance suite at 2e9d80a with the new golden masters: 24/25 (results/acceptance/20261230-122407). The failure was one unit test that read
  the real job record while programs were being installed on the normal MVS; reproduced, test isolated, 141/141 afterwards. No MVS or modern
  suite failed. Transfer demonstration on copy a: 27 screens as expected. Normal MVS: 9 screens as expected.

## Independent QA
Plan: PASS WITH FINDINGS (docs/qa/plan-04-review.md). Golden masters: seven accepted (docs/qa/plan-04-golden-review.md).
Left for plan 05: BKCOMIT and BKSTM do not look at the stage; a hand-written BKREST card with a blank date passes.
Accepted limits: two jobs at the same moment are serialised by SYSCTL DISP=OLD (by reading, not run); a refusal reason is not part of a golden master.

## .NET readiness
PASS (QA): contract, fixtures and six versions agree, 13/13 cases each. Carried forward: posting is guarded by state in the data, not by the
scheduler; a future service must store "posting started" before it changes a balance.
