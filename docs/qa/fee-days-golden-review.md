# QA review of golden candidate: fee_days (2026-12-29)

Reviewer: restricted `qa` agent (read-only). Candidate results/golden-candidates/fee_days, captured from MVS run
results/banktest/20261229-163917.json (jobs 5401-5416) at commit 5ffd24c.

**Verdict: ACCEPT case `fee_days`, digest `b8bf9c84a88cc342a6fd97496ac43426968a7ccef814b986e6a2db56ae49f9a3`.**

## Method
Amounts, counts and statement lines were derived from REQUIREMENTS.md, the two transactions files and tests/banking/base
before opening cases.py, the expected files or the candidate. Labels and column layout are not in REQUIREMENTS; they
were taken from the COBOL record descriptions (banking/cobol, banking/copybooks), also before opening the candidate.

## Hand calculation
Base: 1001 C 1,500.00; 1002 S 25,000.00 at 2.5 %; 2001 C 50.00, limit 1,000.00, 18 %; 3001 C frozen 1,000.00.
Sum 27,550.00.

**20270130** (not month end)
- WDL 100.00: 50.00 -> -50.00, crosses zero, fee 25.00 -> -75.00 (BR-P05). DEP 175.00 -> 100.00.
- Posted 2, history 3, fees 1, credits 175.00, debits 125.00. After: 27,550.00 + 175.00 - 125.00 = 27,600.00.
- 1002: 25,000 x 0.025 / 365 = 1.7123287.. -> 1.712329 (R1). 2001 is positive: no accrual. Accrued 1, nothing posted.

**20270131** (month end)
- WDL 166.25 <= 100.00 + 1,000.00: 100.00 -> -66.25, crosses zero on a new date, fee 25.00 -> -91.25.
- Posted 1, history 2, fees 1, credits 0.00, debits 191.25.
- 1002: accrued 3.424658, INT 3.42 -> 25,003.42, discarded +0.004658.
- 2001: 91.25 x 0.18 / 365 = 16.425 / 365 = 0.045 exactly, ODI half up 0.05 -> -91.30, discarded -0.005000.
- Discarded total -0.000342. After: 27,600.00 + 3.42 - 191.30 = 27,412.12 = 1,500.00 + 25,003.42 - 91.30 + 1,000.00.

## Reports checked
| File | Derived content | Hand-made expected file | Result |
|---|---|---|---|
| 01-BKVAL | read 2, valid 2, rejected 0, 275.00 | none | match |
| 03-BKPOST | 2 / 0 / 3 / 1, 175.00, 125.00 | yes, identical | match |
| 04-BKINT | month end N, read 4, accrued 1, history 0, all amounts 0 | none | match |
| 05-BKREC | 27,550.00 / 175.00 / 125.00 / 27,600.00, 3 PASS, 0.000000 | none | match |
| 06-BKEXC | heading, 0 exceptions | none | match |
| 08-BKVAL | read 1, valid 1, rejected 0, 166.25 | none | match |
| 10-BKPOST | 1 / 0 / 2 / 1, 0.00, 191.25 | yes, identical | match |
| 11-BKINT | month end Y, accrued 2, history 2, 3.42, 0.05, -0.000342 | yes, identical | match |
| 12-BKREC | 27,600.00 / 3.42 / 191.30 / 27,412.12, 3 PASS, -0.000342 | none | match |
| 13-BKSTM | 4 statements; 1002 has INT; 2001 has 6 movements, 50.00 -> -91.30; BR-S02 PASS | none | match |
| 14-BKEXC | heading, 0 exceptions | none | match |
| 16-BKDUMP | balances above, accruals 0, statement opening = closing, 2001 fee date 20270131 | yes, identical | match |

## Run evidence
- Order: BKVAL, BKBKUP, BKPOST, BKINT, BKREC, BKEXC, BKCOMIT; second day the same with BKSTM after BKREC; then BKDUMP.
  This is BR-O01 plus BKCOMIT (D-016). BKBKUP and BKCOMIT print no report by design (manifest `file: null`).
- All 44 steps of the 16 jobs show `IEF142I ... COND CODE 0000`. No skipped step, abend, JCL error or IKF message; the
  only "ABEND" hits in the job output are JCL comments in BKVAL and BKCOMIT.
- The run records commit 5ffd24c without `-dirty`, `problems: []`, `ok: true`.
- The manifest hashes to the digest above; all 12 report hashes match it and the raw reports in results/jobs.

## Origin of the expected files
- Committed at 16:35:50, before the first MVS job of this run. cases.py holds the arithmetic and literals.
- Limit: a run made elsewhere before that and not kept in results/ could not be excluded. The verdict does not depend
  on it, because every value was derived again here.

## Findings (none blocks acceptance)
- Low: the customer lines of expected_dump.txt are copied by cases.py from tests/banking/posting/expected_dump.txt;
  derived here from base/customers.txt and correct.
- Low: a FEE line repeats the id and text of the transaction that caused it. REQUIREMENTS does not define this, so the
  golden master freezes program behaviour here.
- Low (coverage of this case): no second crossing on the same date, no rejects, no zero-balance account without movements.
- The case can fail: a fee charged only once ever changes 10-BKPOST, half-even rounding gives ODI 0.04, and truncating
  the daily accrual gives a discarded total of -0.000344.

## Note by the author of the case (not part of the review)
The six modern versions were run on this case in a temporary worktree before the commit. The expected files had been
written from the hand calculation before that and were not changed afterwards; all six matched on the first run.
