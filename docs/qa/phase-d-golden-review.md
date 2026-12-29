# Phase D golden-master review (D-018)

Reviewer: independent QA agent (read-only). Date: 2026-12-29.
Source run: `results/banktest/20261229-115244.json`. All 10 cases `"ok": true`, `"problems": []`, commit `29f4aac147964e9db18b233606a85f83050b7e6e` (no `-dirty`). `git diff 29f4aac HEAD` is empty. The only untracked file is `a private draft` at the repo root, which is outside `banking/`, `scripts/` and `tests/`.
Candidates: `results/golden-candidates/<case>/`. Digest = `shasum -a 256 results/golden-candidates/<case>/manifest.json`.

## Checks applied to every case
- **Integrity.** All 102 report files listed in the 10 manifests were checked with `shasum -a 256 -c`: 102 OK. There are exactly 102 `.txt` files, so no file is unlisted. Every candidate file is byte-identical to its source `results/jobs/<JOB>-JOBnnnnn-*.report.txt` (same sha256). Every manifest has commit `29f4aac…` and source `results/banktest/20261229-115244.json`.
- **Job order.** Each manifest's job sequence was compared with the case's `case.json` steps, expanded by `scripts/mflib/chain.py`:
  - `plan()` gives `DAILY` = BKVAL, BKBKUP, BKPOST, BKINT, BKREC, [BKSTM at month end], BKEXC, BKCOMIT.
  - A restart gives BKREST followed by the chain from BKPOST.
  - A chain stops at the first job with an exit code other than 0.
  - All 10 sequences match.
- **Job numbers.** They match the run record and `results/jobs/*.txt`. In every case they are contiguous, so there are no hidden reruns. The setup jobs LABLCAT, BKRESET, BKINIT and BKLOADM fall between cases and are not part of any manifest, by design.
- **MVS evidence.**
  - Every IEFACTRT step line for jobs 2100-2272 was extracted.
  - Each manifest `max_rc` equals the highest step RC.
  - The only abend is `POST:SD37` in job 2265 (`IEC031I D37-04 … HERC02.BANK.WORK.HIST`). It is intended.
  - There are no IKF9xx messages.
  - IEF272I "step was not executed" appears only in the four RC-16 refusal jobs (2155, 2159, 2161, 2168). Each one prints a BKCTL `REFUSED` message, which is the intended guard behaviour.
- **Expected files.** 47 hand-derived expected files exist across the cases (`case.json` "expect"). Each was compared with `diff` against its candidate report, and all 47 are byte-identical. The run record also shows 47 `"match": true` and 0 `"match": false`.
- **Offline tests.** `uv run python -m unittest discover -s tests/unit` ran 39 tests, all OK. These include `tests/unit/test_golden.py`: capture refuses failed or dirty runs, accept needs the case name and digest, a master is never overwritten, and compare detects job, RC and text differences.

## daily
- **Digest:** `e37e536efc3936af25112bc1850e664c68d2a10df6f7f5d2cead0074e03d6969`
- **Jobs:** 9 jobs, 7 reports, numbers 2100-2108. Chain for 20270101 (not month end): BKVAL BKBKUP BKPOST BKINT BKREC BKEXC BKCOMIT, then BKDUMP and BKHLIST. All RC 0, no abends.
- **Matches expected files (6):** BKVAL, BKPOST, BKHLIST (all from `posting/`), BKREC, BKEXC, BKDUMP.
- **Checked by hand:**
  - BKVAL valid amount: sum of the 17 cards = 55,955.02.
  - BKREC:
    - Balances before: 1500 + 25000 + 50 + 1000 = 27,550.00.
    - Credits: 200 + 1000 + 24000 + 100 = 25,300.00.
    - Debits: 2000 + 25 + 100 + 1000 + 24000 + 1100 + 25 + 10 + 20 + 995 = 29,275.00.
    - Balances after: 23,575.00, which equals the sum of the dump balances.
  - BKINT (no expected file): 4 accounts read, 1 accrued. Only 2001 accrues (current, −1000.00, rate 0.18): R1 = 180/365 = 0.4931506… → 0.493151, as in the dump. 1001 is positive, 1002 (savings) has balance 0, and 3001 is frozen. Not month end, so 0 history records, 0.00 interest and 0.000000 discarded.
- **Verdict: ACCEPT**

## failures
- **Digest:** `a2e01f42eacc4bc3b94831f40d8e949cf24ff0fb58acf1791ba24423aeca4eea`
- **Jobs:** 38 jobs, 29 reports, numbers 2113-2150.
  - Jobs 1-5: five BKVAL runs. 20290229 and 21000229 end RC 16, which is the intended invalid-date refusal.
  - Jobs 6-11: BKBKUP, BKPOST twice, BKINT, BKREC RC 8, BKSTM RC 8 (the intended BR-R01 and BR-S02 failures).
  - Jobs 12-18: restart for 20270131 (month end): BKREST BKPOST BKINT BKREC BKSTM BKEXC BKCOMIT.
  - Jobs 19-28: BKVAL, BKBKUP, BKINT, BKREC RC 8 (BKPOST skipped), then restart BKREST BKPOST BKINT BKREC BKEXC BKCOMIT.
  - Jobs 29-38: BKVAL, BKBKUP, BKPOST, BKREC RC 8 (BKINT skipped), then the same restart sequence.
  - No abends.
- **Matches expected files (12):** BKVAL for 20000229, 20280229, 20290229 and 21000229; BKREC double_post, 20270131, no_post, 20270201, no_int and 20270202; BKSTM double_post and 20270131.
- **Checked by hand (17 reports without expected files):**
  - BKVAL 20270131 (job 5): 1 read, 1 valid, 100.00.
  - BKVAL 20270201 and 20270202 (jobs 19, 29): 0 records, 0.00.
  - BKPOST for 20270131 (jobs 7, 8, 13):
    - 1 posted, 1 history record, 0 fees, credits 100.00.
    - The second run, made without a restore, prints the same totals because WORK.HIST is recreated. This is consistent with the BR-R01 failure: master 1001 = 1700.00 while history shows 1600.00.
  - BKPOST for 20270201 and 20270202 (jobs 24, 31, 34): all zero.
  - BKINT 20270131 (jobs 9, 14), month end Y:
    - 1002 R1 = 25000 × 0.025 / 365 = 1.7123287… → 1.712329.
    - R2 gives 1.71, so discarded is +0.002329.
    - 1 accrued, 1 history record, credit interest 1.71.
  - BKINT 20270201 and 20270202 (jobs 21, 25, 35): not month end, 1 accrued (1002 at 25,001.71), 0 history records.
  - BKEXC (jobs 17, 27, 37): 0 exceptions each.
  - Consistency across jobs: the restart-day BKREC balances after (27,651.71) equal the next day's balances before.
- **Verdict: ACCEPT**

## guards
- **Digest:** `4fe56917286a83913be6a08a9579d5fc5f26ba65621f9f665ece5e06d3fe2167`
- **Jobs:** 16 jobs, 9 reports, numbers 2155-2170.
  - Job 1: BKREST RC 16 ("DATE IS NOT THE DAY IN PROGRESS"; no day in progress).
  - Jobs 2-4: BKVAL, BKBKUP, BKPOST, all RC 0.
  - Job 5: BKBKUP RC 16 ("A DAY IS IN PROGRESS"; the BACKUP and OPEN steps were not executed).
  - Job 6: BKVAL RC 16.
  - Job 7: BKREST RC 16 for 20270102.
  - Jobs 8-13: the correct restart, BKREST BKPOST BKINT BKREC BKEXC BKCOMIT, all RC 0.
  - Job 14: BKREST RC 16 (date already completed).
  - Jobs 15-16: BKDUMP, BKHLIST.
  - Each RC-16 step matches its `case.json` exit value (2 or 1). No abends.
- **Matches expected files (4):** BKVAL in progress, BKREC (`restart/expected_bkrec_ok`), BKDUMP, BKHLIST (both from `restart/`).
- **Checked by hand:**
  - BKVAL (job 2): 1 record, 100.00.
  - BKPOST (jobs 4, 9): 1 posted, credits 100.00, 0 fees.
  - BKINT (job 10): 1 accrued. This is 1002: 25000 × 0.025 / 365 → 1.712329, as in the dump.
  - BKEXC (job 12): 0 exceptions.
  - The restored and reposted results equal the restart case's reports byte for byte (same sha256), which confirms BR-O04.
- **Verdict: ACCEPT**

## interest
- **Digest:** `aaa168b43aafe7dc260b99084cc1fa5fca798f480ab8f8c215da0cf67107c8c7`
- **Jobs:** 19 jobs, 15 reports, numbers 2175-2193.
  - 20270130 chain (7 jobs) and BKDUMP.
  - 20270131 month-end chain with BKSTM (8 jobs), then BKDUMP and BKHLIST.
  - A rerun of 20270131: BKVAL RC 16 (BR-O02), as intended.
  - No abends.
- **Matches expected files (6):** BKINT for both days, BKDUMP for both days, BKHLIST, BKVAL rerun.
- **Checked by hand:** BKVAL and BKPOST (zero), BKREC for both days, BKSTM, BKEXC (0 exceptions).
  - Balances before = 10000 + 1234.56 − 500 + 5000 + 0 + 100 + 3650 + 365 + 3650 − 0.01 = 23,499.55.
  - Accruals per account, then R2 and the remainder:

    | Account | Accrual (R1 per day) | Accrued at capitalisation | R2 | Remainder |
    |---|---|---|---|---|
    | 4001 | 0.684932 | 1.369864 | 1.37 | −0.000136 |
    | 4002 | 0.059191 | 0.118382 | 0.12 | −0.001618 |
    | 4003 | 0.246575 | 0.493150 | ODI 0.49 | +0.003150 |
    | 4007 | 0.1 exactly | 1.434995 | 1.43 | +0.004995 |
    | 4008 | 0.000010 | 0.005019 | 0.01 | −0.004981 |
    | 4009 | 0.0001 | 0.005000 | 0.01 (exact half, rounded up) | −0.005 |
    | 4010 | 0.000005 | 0.004010 | ODI 0.00, not posted | +0.004010 |

  - 4004 (frozen), 4005 (balance 0) and 4006 (current account in credit) do not accrue, so 7 accounts accrue.
  - Totals: credits 2.94, debits 0.49, 6 history records. Discarded sum = +0.000420, which equals the BKREC R04 value.
  - BKREC 20270131: after = 23,499.55 + 2.94 − 0.49 = 23,502.00, which equals the sum of the dump balances.
  - BKSTM: 9 statements. 4005 is left out (no movements, balance 0). 4004 (frozen, 5,000.00) and 4010 (−0.01) are included. Running balances, negative edit format and BR-S02 PASS all check out, and the dump shows opening := closing.
- **Verdict: ACCEPT**

## posting
- **Digest:** `158f6bc6808ca1a5ead8a0cf97d25acbf36e295927f8be749469c3a4f567b2db`
- **Jobs:** 4 jobs, 4 reports, numbers 2198-2201. BKVAL, BKPOST, BKDUMP, BKHLIST, all RC 0, no abends.
- **Matches expected files (4):** all four reports.
- **Checked by hand:** P01-P17 against `posting/cases.py`. Examples: P03 fee crossing 1001 from 1700 to −300 and then −325; P16 exactly available; P17 one cent over. That gives 10 posted, 7 rejected, 14 history records, 2 fees. BKVAL and BKPOST are byte-identical to the daily case.
- **Verdict: ACCEPT**

## restart
- **Digest:** `d0369441ba86fbc1783eb347cd83e1925b20eb6638433abe4b4cc7233de3c1c8`
- **Jobs:** 14 jobs, 11 reports, numbers 2206-2219. BKVAL, BKBKUP, BKPOST twice, BKINT, BKREC RC 8 (intended BR-R01 FAIL), then restart BKREST BKPOST BKINT BKREC BKEXC BKCOMIT, then BKDUMP and BKHLIST. No abends.
- **Matches expected files (4):** BKREC fail, BKREC ok, BKDUMP, BKHLIST.
- **Checked by hand:**
  - BKVAL: 1 record, 100.00.
  - BKPOST (three runs, all identical): 1 posted, credits 100.00.
  - BKINT (jobs 5, 9): 1 accrued (1002 → 1.712329). The dump shows a single accrual after the restore, so nothing was accrued twice.
  - BKEXC: 0 exceptions.
  - BR-R01 arithmetic: 27,550.00 + 100.00 = 27,650.00, against an actual 27,750.00 before the restart.
- **Verdict: ACCEPT**

## statement
- **Digest:** `5e5e09284be1b26781bec61e2648a95dc5eb9702c76d0fc704b4e15b49da5b7f`
- **Jobs:** 16 jobs, 12 reports, numbers 2224-2239. The 20270130 chain (7 jobs), the 20270131 month-end chain (8 jobs), then BKDUMP. All RC 0, no abends.
- **Matches expected files (2):** BKSTM, BKDUMP.
- **Checked by hand (10 reports without expected files):**
  - 20270130:
    - BKVAL: 100 + 200 + 1000 = 1,300.00.
    - BKPOST: 3 posted. 5 history records (DEP, WDL, FEE, XFO, XFI). 1 fee (2001 goes from 50 to −150). Credits 1,100.00, debits 1,225.00.
    - BKINT: 2 accrued (1002 and 2001).
    - BKREC: 27,550 + 1,100 − 1,225 = 27,425.00.
  - 20270131:
    - BKVAL: 3,000.00.
    - BKPOST: 2 posted. 3 history records. 1 fee (1001 goes from 2600 to −100). Credits 300.00, debits 2,725.00.
    - BKINT: 2 accrued (1002 and 1001). 3 history records: INT 3.29, ODI 0.06 and ODI 0.09. Debit interest 0.15.
    - Discarded = −0.002328 − 0.003699 + 0.001644 = −0.004383. It prints with the fixed leading sign (`-        0.004383`).
    - BKREC: 27,425.00 + 303.29 − 2,725.15 = 25,003.14, which equals the sum of the dump balances. The R04 value is the same negative figure.
  - BKEXC (both days): 0 exceptions.
- **Verdict: ACCEPT**

## validation
- **Digest:** `3431138b685733d96d216082cc7a8db9e4d359a22d0799ba8f829fdff6612790`
- **Jobs:** 3 jobs, 3 reports, numbers 2244-2246. BKVAL, BKPOST, BKEXC, all RC 0, no abends.
- **Matches expected files (2):** BKVAL, BKEXC (14 exceptions, V01-V08 plus P03).
- **Checked by hand:**
  - BKPOST: valid cards 1, 12 and 15 are posted in input order.
    - Card 1: DEP 100 to 1001, giving 1600.
    - Card 12: WDL 1000 (ATM) from 1001, giving 600.
    - Card 15: XFR 50,000 is rejected P03 (available 600 + 500 = 1,100).
    - Totals: 2 posted, 1 rejected, 2 history records, 0 fees, credits 100.00, debits 1,000.00.
  - BKVAL valid amount: 100 + 1000 + 50000 = 51,100.00.
  - Card 16 is rejected V03 rather than V08, which follows the "first failing rule" order.
- **Verdict: ACCEPT**

## volume
- **Digest:** `b8ea44ac6f86b4dfe3136663035c1170bf3a8bc1429b799c1cfd68e6e8ae7518`
- **Jobs:** 8 jobs, 6 reports, numbers 2251-2258. The 20270115 chain (7 jobs), then BKDUMP. All RC 0, no abends.
- **Matches expected files (4):** BKVAL, BKPOST, BKREC, BKDUMP. These come from the independent model `tests/banking/volume/cases.py`.
- **Independent posting simulation.** I wrote my own posting of all 5,000 transactions in awk, using integer cents and BR-P01..P05 in input order. The starting state came from the opening balance, overdraft limit, type and status in the dump.
  - It reproduces BKPOST exactly: posted 4,302, rejected 698, history 5,076, fees 6, credits 5,505,038.97, debits 2,713,133.59.
  - It reproduces all 200 final balances.
- **BKEXC, 698 lines:**
  - Per reason: P01 = 122, P02 = 369 (both computed from the inputs alone) and P03 = 207 (from the simulation). These equal the report totals.
  - All 698 lines carry the reason my simulation derives for that card.
  - Lines are sorted by reason, then by transaction id.
  - The record text in each line equals its input card.
  - No reject is missing.
- **BKINT:** 200 accounts read and 65 accrued. From the dump, 61 active savings accounts have a positive balance and 4 active current accounts are negative. 14 accounts are inactive: 9 frozen (i mod 23 = 7) and 5 closed (i mod 41 = 9).
  - R1 spot check on 11 accounts, including 5000003, 5000099 and 5000151 (an overdraft account). All are correct after half-up rounding to 6 places.
- **BKREC:** before = 2,912,842.10, which equals the sum of the opening balances; after = 5,704,747.48, which equals the sum of the dump balances.
- **Verdict: ACCEPT**

## volume_restart
- **Digest:** `1b68bf16d3f9778e25ec9437e471b02e664e6932f360cb31a8b891742c40b711`
- **Jobs:** 10 jobs, 6 reports, numbers 2263-2272.
  - BKVAL, BKBKUP.
  - BKPOST job 2265: CLEAN RC 0, then POST `AB SD37` (`IEC031I D37-04` on WORK.HIST with `HISTSPC=(TRK,(1,0))`). It produced no report. This is the intended `"exit": 2`, recorded as `abends: ["POST:SD37"]`.
  - Restart: BKREST RC 0, then BKPOST BKINT BKREC BKEXC BKCOMIT.
  - BKDUMP.
- **Matches expected files (3):** BKPOST, BKREC, BKDUMP (all from `volume/`).
- **Checked by hand:** BKVAL, BKINT and BKEXC are byte-identical (same sha256) to the volume case's reports, which were verified independently above. All six reports equal the uninterrupted run, which confirms BR-O03 and BR-O04.
- **Verdict: ACCEPT**

## Overall summary

| Case | Jobs | Reports | Matches expected files | Verdict |
|---|---|---|---|---|
| daily | 9 | 7 | 6 | ACCEPT |
| failures | 38 | 29 | 12 | ACCEPT |
| guards | 16 | 9 | 4 | ACCEPT |
| interest | 19 | 15 | 6 | ACCEPT |
| posting | 4 | 4 | 4 | ACCEPT |
| restart | 14 | 11 | 4 | ACCEPT |
| statement | 16 | 12 | 2 | ACCEPT |
| validation | 3 | 3 | 2 | ACCEPT |
| volume | 8 | 6 | 4 | ACCEPT |
| volume_restart | 10 | 6 | 3 | ACCEPT |
| **Total** | **137** | **102** | **47** | |

All 10 candidates may be promoted with `uv run scripts/golden.py accept CASE --review docs/qa/phase-d-golden-review.md`.

## Findings
- **High:** none.
- **Medium:** none.
- **Low:**
  1. **Abended job shows `max_rc` 0.** The manifest records `max_rc` 0 for the abended BKPOST job 2265, because it is the highest RC of the steps that completed. The abend is captured separately in `abends` and is compared too (`FIELDS = ("max_rc", "abends")` in `scripts/mflib/golden.py`), so nothing is lost. A reader may still take "max_rc 0" for success.
  2. **BKINT reports count accruals but do not name accounts.** The BKINT reports for daily, guards and restart are byte-identical even though different accounts accrue (2001 in daily, 1002 in the others). Per-account accrual correctness is only fixed by BKDUMP.
  3. **Some volume checks rest only on QA's ad-hoc simulation.** The volume BKEXC per-reason split (122/369/207) and BKINT (65 accrued) have no hand-derived or model-derived expected file. Recommendation: have `tests/banking/volume/cases.py` also emit expected BKEXC and BKINT reports.
  4. **Dirty check covers only three directories.** `git_head()` marks a run dirty only for changes under `banking/`, `scripts/` and `tests/`. A changed `docs/banking/REQUIREMENTS.md` would not mark a run dirty. This is acceptable, but should be stated in the runbook.
  5. **Not re-executed.** `scripts/regress.py` was not run: its suites cover payroll only and do not touch the banking chain. `banktest.py` was not rerun, as instructed. MVS evidence comes from the recorded run 20261229-115244 and its `results/jobs/` outputs.

---
Recorded verbatim by the director from the QA agent's report; the QA agent is read-only and cannot write files.
