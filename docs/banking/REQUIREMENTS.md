# Retail banking batch system — business requirements (v1, 2026-12-29)

Synthetic retail bank, nightly batch on MVS 3.8j. This document is the single source for expected test results:
golden masters are derived from these rules by hand, never from program output. Every rule has an id (BR-xxx) that
programs, tests and the reverse-engineering inventory reference. Status: approved by the user 2026-12-29.

## 1. Entities
- **Customer** (CUSTMAST, VSAM KSDS): customer id (8 digits), name, address (3 lines), status A (active) / X (exited).
- **Account** (ACCTMAST, VSAM KSDS): account number (10 digits), customer id, type C (current) or S (savings),
  status A (active) / F (frozen) / C (closed), balance, overdraft limit, credit rate, overdraft rate,
  accrued credit interest, accrued debit interest, statement opening balance, last activity date.
- **Transaction** (daily input, sequential): transaction id, business date, type, account(s), amount, channel, text.
- **History** (GDG, one generation per business day): every posted movement, including fees and interest.

## 2. Money and rounding (all rules)
- Amounts are decimal with 2 places (cents). Balances: up to ±999,999,999.99. Single transaction: ≤ 50,000.00.
- Rates are annual fractions with 5 places (2.50 % = 0.02500). Day count: actual/365 fixed, every calendar day
  of the run counts as one day (one run per business date).
- Interest accruals are kept with 6 decimal places.
- **R1** Daily accrual = round_half_up(balance × rate ÷ 365, 6 decimals), computed exactly (no intermediate rounding).
- **R2** Capitalised interest = round_half_up(accrued, 2 decimals). The sub-cent remainder is discarded and its total
  is reported in reconciliation (BR-R04).
- **R3** No other rounding occurs; all other arithmetic is exact in cents.
- round_half_up rounds 0.5 away from zero (…5 → up in magnitude).

## 3. Daily transaction input (TRANIN, 80-byte card image, EBCDIC on MVS)
| Cols | Field | Format |
|---|---|---|
| 1-12 | Transaction id | X(12), not blank |
| 13-20 | Business date | YYYYMMDD |
| 21-23 | Type | DEP deposit, WDL withdrawal, XFR transfer |
| 24-33 | Account | 10 digits (for XFR: debited account) |
| 34-43 | To account | 10 digits for XFR, blank otherwise |
| 44-54 | Amount | 9(9)V99, unsigned, implied decimal point |
| 55-56 | Channel | BR branch, AT ATM, ON online |
| 57-80 | Description | free text |

## 4. Validation (job BKVAL) — first failing rule gives the reject reason
- **BR-V01** Transaction id not blank. Reason `V01`.
- **BR-V02** Business date numeric and equal to the run's business date. `V02`.
- **BR-V03** Type is DEP, WDL or XFR. `V03`.
- **BR-V04** Account is 10 digits and not all zeros. `V04`.
- **BR-V05** XFR: to-account 10 digits, not zero, different from account. Other types: to-account blank. `V05`.
- **BR-V06** Amount numeric, > 0 and ≤ 50,000.00. `V06`.
- **BR-V07** Channel is BR, AT or ON; an ATM (AT) withdrawal is ≤ 1,000.00. `V07`.
- **BR-V08** Duplicate transaction id within the day: the first occurrence (input order) is kept, later ones are
  rejected `V08`, even if the first occurrence was rejected for another reason.
- Validation does not read the masters. Output: valid transactions in input order, rejects, control totals
  (records read, valid, rejected, valid amount total).

## 5. Posting (job BKPOST) — valid transactions in input order
- **BR-P01** Every referenced account must exist. XFR: both. Reject `P01`.
- **BR-P02** Every referenced account must be status A. Reject `P02`.
- **BR-P03** A debit (WDL, XFR from-side) requires amount ≤ balance + overdraft limit. Savings accounts have
  overdraft limit 0. Reject `P03` (insufficient funds).
- **BR-P04** A transfer is all-or-nothing: P01-P03 are checked for both accounts before either is updated.
- **BR-P05** Overdraft fee: a posted debit that takes a current account's balance from ≥ 0 to < 0 is followed by a
  fee of 25.00 (history type FEE). The fee is not limited by the overdraft limit. At most one fee per account per day.
- **BR-P06** Each posted movement updates the balance and last activity date and writes one history record
  (DEP, WDL, XFO transfer out, XFI transfer in, FEE).
- Rejects keep the input record and reason. Control totals: posted count, rejected count, credit total, debit total.

## 6. Interest (job BKINT) — after posting, every run
- **BR-I01** Savings, status A, balance > 0: accrued credit += R1(balance, credit rate).
- **BR-I02** Current, status A, balance < 0: accrued debit += R1(|balance|, overdraft rate).
- **BR-I03** Month-end run (business date is the last day of its month): capitalise per R2. Credit interest is
  posted as INT (credit), debit interest as ODI (debit, not limited by the overdraft limit); accruals reset to 0.
  Accrual for the month-end day is added before capitalisation.
- Frozen and closed accounts neither accrue nor capitalise (accruals are kept unchanged).
- Clarification (2026-12-29, implementation): a capitalised amount of 0.00 is not posted (no history record),
  but the accrual is still reset and its value counts as discarded (R2). Interest records have sequence 999999
  (after the day's transactions) and set the last activity date. The discarded total is signed: accrued minus
  capitalised, so half-up rounding can make it negative.

## 7. Reconciliation (job BKREC) — gate before statements
- **BR-R01** Σ balances after = Σ balances before + credits − debits, over all accounts.
- **BR-R02** Records read = valid + validation rejects; valid = posted + posting rejects.
- **BR-R03** Totals reported by BKVAL, BKPOST and BKINT (control file) equal totals recomputed from history.
- **BR-R04** Report the discarded sub-cent total from R2.
- **BR-R05** Every account by itself: starting with the backup, the expected movements (BR-R06), fees (BR-P05) and interest (BR-I01..I03) give
  exactly the balance and the accruals of the master. An account in only one of backup and master is an error.
- **BR-R06** Every valid transaction by itself: it is either in the posting rejects or has exactly its movements in the day's history, with
  date, type, amount, account, transaction id and running balance: DEP +; WDL -; XFR XFO - on the from-account and XFI + on the to-account; FEE and
  INT/ODI where the rules give them. Errors: a missing, extra or different movement; a movement of an account that is not active (BR-P02) or
  without the funds (BR-P03); a reject that is no valid transaction or appears twice; a reject whose reason does not hold for its account
  (P01 although it exists, P02 although it is active, P03 although the amount was available, any other reason). Not checked: P01 and P02 of a
  transfer, because the reason may lie with the other account.
- The expected movements come from WORK.VALID and WORK.POSTREJ only, never from history or master. R05 and R06 are printed only when they fail:
  number of errors and the first one in account (then sequence) order.
- Any mismatch: RC 8, reconciliation report lists each failed check, the batch stops (no statements).

## 8. Statements (job BKSTM) — month-end only
- **BR-S01** One statement per account with movements in the month or a non-zero balance: customer name and
  address, account, opening balance (statement opening balance), each history record of the month in posting order
  with running balance, closing balance. Then the statement opening balance := closing balance.
- **BR-S02** Closing balance on the statement equals the master balance (else RC 8).

## 9. Exception report (job BKEXC)
- **BR-E01** All validation and posting rejects of the day, ordered by reason code then transaction id, with
  reason text and the original input record; totals per reason.

## 10. Operations, restart and recovery
- **BR-O01** Job chain per business date: BKVAL → BKBKUP (back up both masters) → BKPOST → BKINT → BKREC →
  (month-end) BKSTM → BKEXC. A job runs only if its predecessor ended with RC ≤ 4.
- **BR-O02** A business date that completed successfully is never processed again (prevents double posting).
- **BR-O03** Restart after a failure in or after BKPOST: restore both masters from the BKBKUP backup, then rerun
  from BKPOST. Validation output is reused. Restart after a failure in BKVAL: rerun from BKVAL.
  Clarified 2026-12-29 (QA finding H1): SYSCTL holds the last completed date and the day in progress (set
  by BKBKUP after a good backup, cleared by BKCOMIT). A new day is refused while a day is in progress;
  restart and commit are refused unless the date is the day in progress (BKORULE, RC 16).
- **BR-O05** (2026-12-30, D-025) Posting and interest change the masters at most once per opened day. SYSCTL records the stage of the day in progress:
  OPENED (BKBKUP or a complete BKREST) → POSTING → POSTED (BKPOST) → INTEREST → INTDONE (BKINT). BKPOST runs only at OPENED and BKINT
  only at POSTED, for the day in progress; otherwise they are refused (RC 16) before any dataset is deleted or changed. The first of each
  pair is recorded before the masters are touched, the second after the step ended with RC ≤ 4. A day found at POSTING, INTEREST or
  RESTORE (BKREST did not finish) must go on with BKREST, which returns it to OPENED.
- **BR-O06** (2026-12-30, D-026) A day is closed only when it is complete. Kept with the stage in SYSCTL and forgotten at every new posting or
  restore: BKREC passed (RC 0), BKEXC printed the exceptions, BKSTM passed (month end only). BKCOMIT is refused (RC 16) unless the date is the
  day in progress, the stage is INTDONE and all of these are recorded; nothing is copied or closed then.
  - BKREC and BKEXC may run at any time; their result is recorded only for the day in progress at INTDONE. A new BKREC run and BKLOADM
    forget the earlier pass, so the last run counts.
  - BKSTM changes the opening balances of the statements: it runs once per posted day, at month end, at INTDONE. After it stopped or failed
    only BKREST goes on.
  - BKBKUP opens a day only if the last good validation is of that date.
- **BR-O07** (approved by the user 2026-12-30, D-027) A month end is never skipped. A new day is refused (RC 16) unless it is in the month of the
  last completed date or, when that date was a month end, in the next month. Other dates may be skipped; no interest is accrued for them. The
  first day of a new system may be any date.
- **BR-O04** All money results after a restart equal those of an uninterrupted run.
- Implementation (decision D-016): the day's history is kept in WORK.HIST until the last job, BKCOMIT, copies it
  to a new history generation and records the date as completed. A failed day therefore leaves no permanent
  history; a restart restores the masters and recreates every WORK dataset.

## 11. Out of scope (v1)
Account opening/closing transactions, currencies, holidays (every calendar day is a business date), cheques,
standing orders, customer-level aggregation, online access.
