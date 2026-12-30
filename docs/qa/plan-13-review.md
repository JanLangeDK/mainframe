# Plan 13: independent QA review

Reports of the independent reviewer, unchanged except for paths of temporary folders.

## Round 1

**Verdict: PASS WITH FINDINGS** on source and existing evidence. There is no HIGH finding and I found no program defect that misposts money. Acceptance still needs the open rerun. I started no MVS job, so I did not run `regress.py`. Unit tests: 149 OK.

## The six failed checks: expectations wrong, programs right
- **2001 (five checks):** `tests/banking/base/accounts.txt` gives 50.00 and limit 1000.00, and EXPECTED.md's own opening balances say 1000.
  - 150.01 ≤ 1050.00, so BR-P03 posts it. 50.00 − 150.01 = −100.01, less the 25.00 fee (BR-P05) = **−125.01**, as MVS gave.
  - New value: 1050.01 > 1050.00, so P03 and the balance stays 50.00. Correct.
- **OBEXTR refusal (one check):** EXTRACT is the last step, so RC 16 skips nothing and gives exit 1. `onlinetest.py:546` already expected that for the same job. The refusal message was found.
- **Other amounts, by hand:** 1001: 1500+100−25 = 1575, then +1 = 1576. 1002: 25000−10+5 = 24995, then −1 = 24994. Both match MVS.

This is not a test bent to the output, but it dropped a case (finding 3).

## Criteria
| Item | Result |
|---|---|
| Pending, then posted once | Met. OBEXTR job 1688 NEW 5; OBSTAT job 1698 POSTED 5; balances as above after BKPOST, BKREST, BKPOST |
| Abend before and after REWRITE | Met for WDL (before) and DEP (after) |
| Rejection traceable | Not yet shown for cash; rerun needed. The same code passes for a transfer (A11) |
| No mixed record format | PENDING met, archive not shown (finding 1) |
| Other regressions | `main` passed in this run; the rest is open |
| PENDREC | 120 bytes. OBINQ, OBSTAT, OBLIST, OBEXTR, OBDAYCK and OBXFR handle the type; OBARCH copies whole records |
| Rights | The account check comes before recording for every type. Teller refused on 3001 for both types |
| Compile | RC ≤ 4. IKF4072I is benign; the only other warning is one IKF5011I in OBCUS (plan 12) |

## Findings
1. **MEDIUM – An unconverted archive goes unnoticed.** `OBEXTR.cbl:93-95` checks PENDING only, but D-036 says the refusal guarantees one format.
   - Scenario: OBTYPE step CURRENT succeeds and ARCHIVE fails, or its last writes are lost in a crash. OBEXTR then runs normally and PENDARC keeps blank types for good.
   - Effect: screens still say TRANSFER, OBARCL shows a blank type, and an export has mixed formats.
   - No test converts an archived request: in jobs 1704 and 1705 the step saw only the control record (`CHANGED 0 UNCHANGED 1`).

2. **MEDIUM – The "OBTYPE again" check cannot fail on its count.** `onlinetest.py:801-803` looks for `OBTYPE CHANGED 0000000` anywhere in the output, and the ARCHIVE step always prints it. Job 1704, the first run, contains it too (line 109).
   - Scenario: an OBTYPE that rewrites every record each time still passes.
   - The program is right: job 1705 shows 0 for both steps. Compare the counts per step.

3. **LOW – Cash withdrawal into overdraft is no longer tested.** The replaced 150.01 was the only online WDL with a fee. EXPECTED.md also says the case shows that the fee is not part of the funds test, but 1050.01 is rejected either way. A withdrawal of 1050.00 (posted, −1025.00) would show it.

4. **LOW – An unconverted unused number opens the wrong screen.** `OBXFR.cbl:197` copies the blank type, and `SEND-REQUEST` then shows DEPOSIT REQUEST.
   - Scenario: OBTYPE was forgotten and a teller finishes an old transfer number with option 3. By source, Enter then gives `TO ACCOUNT: TYPE 10 DIGITS` on the transfer screen. Nothing is misposted.
   - Only the RUNBOOK order prevents it. Not tested.

5. **LOW – Gaps for the new types:**
   - "Asked again, not recorded again" only displays the request. No cash form is submitted twice, so the type comparison at `OBXFR.cbl:388` is untested for cash.
   - No successful supervisor deposit or withdrawal, and no teller refused another user's cash request.
   - OBTYPE is never interrupted. By source a rerun is safe.

6. **LOW – Texts:**
   - The inquiry screen still says `NOT YET POSTED (TRANSFER REQUESTS, ...)` above deposits and withdrawals (evidence screen 007).
   - The OBTYPE procedure is under "Customer copy (D-035)" in `RUNBOOK.md:98-100`.
   - The OBEXTR header still speaks of transfers only, and its RC 16 list omits the missing type.

7. **LOW – Evidence identity.** The log is not from `p13-tested` (777ce5b, 17:57:23): that tag already holds 1050.01, while the run started at 17:48 and used 150.01. It fits 1ba29d1. `banking/` is identical in 1ba29d1, the tag and 3672230, so the program evidence stands. The acceptance record must name the right commit.

## .NET-readiness gate: content passes, NOT YET RECORDED (blocks acceptance only)
- **Batch contract:** unchanged. No diff since fe20a9c in `banking/cobol`, `banking/copybooks`, `banking/jcl`, `modernization`, `tests/banking` or `docs/banking`. DEP and WDL were already in REQUIREMENTS §3. I did not rerun the modern versions.
- **Online contract:** types, meaning, rights and exact amounts are in `cash.json`, STATUS.md, PENDREC and D-036, machine-readable and derived from the base data.
- **Not to be copied:** the blank type and OBTYPE are legacy migration only.
- **Missing:** a plan 13 acceptance record with this gate, the source commit, the rerun and the modern-version results.

**Before acceptance:** rerun `cash` and the full suite, fix 2, and either fix 1 or correct D-036 and test an archived request.

## Round 2

**Verdict: PASS WITH FINDINGS (LOW only)** for c892f54. Still open: full suite, recovery test, acceptance record. I started no MVS job. Unit tests: 150 OK.

**Evidence checked**
- `b13r.log`: 28 jobs OK, no abend; besides the benign IKF4072I, one IKF5011I in OBCUS (plan 12).
- `o13r.log`: 107 PASS, 0 FAIL. The one NOT OK job (OBEXTR 3558) is the intended refusal A12.
- 9460591 and c892f54 differ in parse.py, its test, the volume.py label **and one wording in EXPECTED.md** ("before the pause"), which you did not list. No program or cash test differs.
- By hand:
  - 2001: 50 − 1050 − 25 = −1025.00
  - 1002: 25000 − 10 + 5 + 7 = 25002.00, then 25001.00
  - 1001: 1575.00, then 1576.00

  All match the passed checks.

| # | Status | Evidence |
|---|---|---|
| 1 Archive unnoticed | **Closed** | The archive is converted first, and PENDING only after RC 0, so a failed archive step leaves OBEXTR refusing. Two archived requests were converted (`CHANGED 2`). The remaining gap (only the archive has old requests) is stated in D-036 and RUNBOOK, with OBARCL as the check |
| 2 Check could not fail | **Closed** | Counts are compared per step: 2 and 1, then 0 and 0. The job outputs agree |
| 3 Overdraft and fee | **Closed** | 1050.00 posted with the fee, 1050.01 rejected P03: both sides of the limit |
| 4 Wrong screen | **Closed** | `OBXFR.cbl:197` refuses a blank type after the owner check. Passed on MVS for a recorded request; an unused number takes the same path by source |
| 5 Test gaps | **Closed except one** | Passed: the same cash form sent by two users gives `ALREADY RECORDED BEFORE`; supervisor under the teller's number and on his own; teller refused the supervisor's deposit. Still untested: OBTYPE interrupted |
| 6 Texts | **Closed** | Inquiry text, OBEXTR header and RUNBOOK section corrected |
| 7 Evidence identity | **Open until the acceptance record** | It must name the tested commit |

**New or remaining findings**
1. **LOW – Interrupted OBTYPE is not tested.** Scenario: it stops halfway through PENDING. By source, OBEXTR refuses and a rerun changes only blank types. Test it, or state in the acceptance record that this rests on source review.
2. **LOW – Cosmetic:** `OBSINQ.bms:82` shows three blanks in `ONLINE REQUESTS,   NOT IN`.

Neither blocks acceptance.

**.NET-readiness gate: content PASS, record still missing**
- **Batch contract:** unchanged. No diff since fe20a9c in the batch COBOL, copybooks, JCL, `modernization`, `tests/banking` or `docs/banking`.
- **Online contract:** `cash.json` now also covers the supervisor's rights, the overdraft limit and the fee, with values that follow from the base data.
- **Not to be copied:** the blank type and OBTYPE.
- **To pass finally:** the acceptance record must contain this gate, the tested commit, the full-suite result and the results of the modern versions. I did not rerun those.
