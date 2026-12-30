# QA review of plan 06 (2026-12-30)

- **Scope:** worktree `/private/tmp/claude-501/s/834351471151/scratchpad/p06`, branch plan-06, commit c21d37e, compared with main (2556829). All relative paths below are in that worktree.
- **Method:** source review, hand calculation, offline runs, and reading existing MVS job output. No MVS job was submitted and no source was changed. My offline runs wrote only their normal evidence under `results/banktest/`.

## Overall verdict: PASS WITH FINDINGS

The new checks do what they were built for. Compensating errors that pass R01-R03 now fail BKREC with RC 8, and the day cannot be closed. I found no false alarm on correct days, by reading the code or in the runs I could see.

There is no critical or high finding. Before acceptance:
- **M1:** state the gap in the documents, or close it in the code.
- **M2:** wait for the acceptance run. The MVS run of `detail` that I could see used an older BKREXP than the commit.
- **M3:** add the true double-posting case that the plan asks for.

## Findings

### Medium

**M1. A transaction that should have been rejected but was posted passes all six checks, and the documents do not say so.**
- `banking/cobol/BKRACC.cbl`, CHECK-EXPECTED, applies every non-rejected transaction and matches it with history. It never tests account status or available funds. AC-OD-LIMIT is used only in CHECK-REJECT (line 147). AC-STATUS and BKPRULE do not occur in the program.
- Example: a withdrawal of 9,000.00 from 1001 (balance 1,200.00, limit 500.00), or any debit on a frozen account, that is wrongly posted. Expected movement, history and master all agree, so R01-R06 pass.
- All six modern versions do the same (for example `Detail.cs`, `Apply`).
- D-029 and REQUIREMENTS section 7 list only "P01/P02 rejects are not checked". They say nothing about wrong acceptance. Plan 06, scope item 1, asks for "rejection outcomes".
- Related gaps in CHECK-REJECT:
  - A wrong P01 or P02 on a DEP or WDL passes, although only one account is involved and it could be checked. This is documented.
  - A DEP rejected with P03 passes when the amount is above balance + limit. BR-P03 never applies to deposits.
  - A reject with any other reason code, or a blank one, passes for a known account.
- Basis: source reading. I could not build a fixture (read-only).

**M2. The MVS evidence I could see for `detail` is not for the committed BKREXP.**
- `results/staging-b/banktest/20261230-135132.json` (`detail`, ok = true) has commit `2556829...-dirty` and finished at 13:51.
- BKREXP.cbl was last changed at 13:53:00 and rebuilt at 13:55 (JOB09412 on b, JOB09372 on a).
- The listings of JOB09319 and JOB09372 differ in logic: stray rejects now get leg `0` instead of `1`. Case 5 of `detail` tests exactly this path. The volume run (13:52) also used the old module.
- The acceptance run `results/acceptance/20261230-135604` uses the new modules. When I last looked, only `guards` had finished (golden match, BKREC JOB09429 RC 0). `detail`, `volume`, `month_end`, `fee_days`, `failures` and `restart` had no MVS result yet.
- Needed: accept only on that run's results.

**M3. Negative coverage is narrow, and the literal "double posting" fixture is missing.**
- Plan scope item 3 asks for a "compensating double posting". Case 1 posts one transfer with a double amount (200.00). A transfer posted twice, which gives two EXTRA movements, is not tested.
- No negative test, on MVS or offline, for:
  - a missing, extra or wrong FEE
  - a wrong INT or ODI
  - an account in only one of backup and master
  - a movement for an unknown account
  - a P03 reject although funds were available
  - a duplicate or stray reject for an unknown account
- The matching good paths are tested (`fee_days`, `month_end`, `volume`).
- A double-posting case is possible with BKFIXV: post two identical 100.00 transfers with different ids, then replace WORK.VALID by the first. By hand:
  - Totals agree.
  - R05: 2 accounts, first 1001, expected 1,400.00, found 1,300.00.
  - R06: 2 movements, first EXTRA, account 1001, SEQ 000002.

**M4. Five of six modern versions, including C#, miss a duplicated reject record that the COBOL finds.**
- COBOL merges one to one by sequence (`BKREXP.cbl`, MATCH-ONE). The second copy of a reject becomes a stray reject (ERR), so R06 fails.
- C# uses sets (`Detail.cs`, `Movements`, validKeys and rejectedKeys). Both copies are found in validKeys, become REJ and pass when the reason is P01 or P02. R02 does not help, because it uses the counts in POSTCTL.
- A valid record that is duplicated and rejected once is also missed.
- The same construction is in python-semantic, python-architectural, java-semantic and rust-semantic. Only python-direct merges like the COBOL.
- CONTRACT.md says "merged by sequence" and that the COBOL defines the counting.
- Only a software fault can cause this state and no test reaches it. It matters because C# is the reference for the later .NET work.

### Low

**L1. Other master fields are not compared.** R05 compares balance and the two accruals, as specified. A change of status, overdraft limit, rates, customer id or fee date between backup and master passes. So does a wrong history text. Add this to the limits in D-029.

**L2. The number of errors can be much higher than the number of causes.** The running balance is part of the comparison, so one wrong amount makes every later correct movement of that account DIFFERS. A following P03 check then also uses the shifted balance. RUNBOOK and CONTRACT ("one wrong movement counts once") should say that the first error of each account is the one to look at.

**L3. A stray reject for an unknown account is reported as MISSING, not REJECT** (UNKNOWN-EXPECTED). RUNBOOK explains MISSING as "no such record" and REJECT as "a reject that is not right".

**L4. python-direct passes when DETCTL is empty; the COBOL fails.** `bkrec.py` tests only for "F", and `io.first` returns spaces at end of file. BKREC.cbl sets F for both checks. In COBOL the account, kind and id of the first error are then not initialised and would print undefined bytes. Not reachable in the normal chain, because DETAIL always writes one record.

**L5. RUNBOOK tells the operator to compare WORK.VALID, but no job lists it.** WORK.HIST has BKHLIST and the rejects are in BKEXC.

**L6. The BKFIXV guard depends on a comment, and nothing tests it.** The comment at `bank.py:26` still names only BKLOADM and OBINIT. I found no unit test that uses may_run.

**L7. `modernization/banking/README.md` says "17/17 cases, golden match".** The acceptance logs show 14/17 for all six versions, and `detail` has "GOLDEN none". This becomes true only after the golden masters are replaced and one for `detail` is accepted.

## Attempts that did not break it

| Attempt | Result |
|---|---|
| Record offsets and sort keys | Right. EXPREC: account 1-10, seq 11-16, leg 17, so key (1,17). HISTREC: account 9-18, seq 19-24, leg 77. EXPREC, HISTREC and DETCTL are 80 bytes, WORKTRN 90. New report lines are 80. |
| BKFIXV record | Right: 80 + 6 at column 81 + 4 blanks at 87 = 90. |
| SORT with no records | Right. IER054I 0 in, 0 out, RC 0 (JOB09352, JOB09357). The pre-written empty outputs work. |
| Read after end of file | Right. Each file is read again only while its key is the current one. HIGH-VALUES ends the loop. BKREXP tests both EOF switches first. |
| Fee and transfer in one transaction | Right. Posting writes legs 1, 3, 2, but leg 2 is on another account, so each account is in order. |
| To-account with the lower key | Right. Both legs are separate records, sorted by account. |
| Two debits on one day | Right. AC-FEE-DATE is set in the expected account, so there is one fee. |
| Savings with a limit | Right. The limit is added only for type C, as in BKPRULE. |
| INT and ODI, zero interest, frozen account | Right. INT has the balance before ODI in both programs. A zero amount expects no record. BKIRULE leaves frozen accounts unchanged. |
| P01 or P02 caused by the to-account | No false alarm. |
| Partial posting, then restart | Right by reading: BKPOST recreates history and rejects, and the backup is unchanged. `volume_restart` matches offline in all six versions. |
| COBOL-68 rules | No violation. BKREXP and BKRACC give only IKF4072I (known benign). BKREC also gives IKF5011I on the two COMPUTE RA-VALUE statements, which are unchanged and bounded by the 13-digit totals. COB RC 4, LKED RC 0. |

**Volume**
- 5,000 transactions gave 5,768 expected and 5,076 history records. All nine steps ended RC 0 (JOB09330, with the older BKREXP).
- SORT allocates its work files from the input size. Its estimate was 16,752 records for this input.
- &&EXP has the same space as WORK.HIST, (TRK,(30,30)), but also holds the rejects. At a much higher volume it can fill first. BKREC would then abend and the day would stay open, which is safe.
- More than 5,000 was not tested. Error counts above 99,999 lose digits, but the check still fails.

**BKFIXV permission**
- `bank.py run` and `obank.py run` both call may_run. The JCL contains "TEST ENVIRONMENT ONLY", so both refuse on the normal MVS without `--confirm`. The marker also survives the change of prefix to HERC02.OBANK.
- Two ways around it existed before this plan: MF_EXPERIMENT allows HERC02.BANK (never OBANK), and submit.py takes any JCL file.

## Hand calculations

Start: 1001 1,500.00; 1002 25,000.00; 2001 50.00; 3001 1,000.00; sum 27,550.00. Asked for each day: 100.00 from 1001 to 1002.

| Day | Posted | Expected | Found | R05 | R06 |
|---|---|---|---|---|---|
| 0104 | XFR 200.00 | 1001 1,400.00; 1002 25,100.00 | 1,300.00; 25,200.00 | 2, first 1001 | 2, first DIFFERS 1001 |
| 0105 | XFR 100.00 to 2001 | 1001 1,300.00; 1002 25,200.00; 2001 50.00 | 1,300.00; 25,100.00; 150.00 | 2, first 1002 | 2, first MISSING 1002 |
| 0106 | WDL 100.00 | 1001 1,200.00; 1002 25,300.00 | 1,200.00; 25,200.00 | 1, 1002 | 2, first DIFFERS 1001 |
| 0107 | none, masters shifted | 1001 1,200.00; 1002 25,300.00 | 1,100.00; 25,400.00 | 2, first 1001 | pass |
| 0108 | WDL 9,000.00, rejected (limit gives 1,700.00) | 1001 1,100.00; 1002 25,400.00 | 1,200.00; 25,300.00 | 2, first 1001 | 3, first REJECT 1001 |

On 0106 the sum after is 27,450.00 = 27,550.00 - 100.00, so R01 passes. All ten expected files agree with these values.

Changed expected files:
- **failures, reloaded:** 1001 1,600.00 against 1,500.00; 1002 25,001.71 against 25,000.00 (25,000 x 0.025 / 365 = 1.712329, INT 1.71). 2 accounts, history right. Agrees.
- **failures, no_post:** the accrual of 1002 is missing (balance equal, 25,001.71), 1 account. The DEP and INT of 0131 are both extra, first 1001. Agrees.
- **failures, no_int:** the accrual of 1002 is missing, 1 account. Agrees.
- **restart:** 1001 1,600.00 against 1,500.00, and 1002 lost its accrual of 1.712329. 2 accounts. Agrees.

Good days:
- **fee_days, 0131:** 2001 100.00 - 166.25 = -66.25, fee gives -91.25. Accrual 91.25 x 0.18 / 365 = 0.045000, ODI 0.05, balance -91.30. The expected path in BKRACC gives the same.
- **volume:** 2,912,842.10 + 5,505,038.97 - 2,713,133.59 = 5,704,747.48. Agrees.

## Execution evidence

- **Offline `detail`:** csharp-semantic and python-direct 1/1, all ten reports match. My csharp-semantic run of fee_days, month_end, volume, restart and failures matched every expected file. Only the golden masters of restart and failures differ, as announced.
- **All six modern versions (acceptance logs):** 14/17. In the csharp-semantic, python-direct, java-semantic, rust-semantic, python-semantic and python-architectural logs there are three GOLDEN DIFF each and no PROBLEM line. I confirmed two of the three by name (failures, restart); the position of the third fits commit_gate.
- **Unit tests:** 143, OK. `analyse.py --check`: up to date.
- **MVS `detail` (older BKREXP, see M2):** in the failing jobs JOB09312, 09326, 09339 and 09352, REC ends RC 8 and DONE is not executed, as intended. No abend and no IKF9xx in the six job outputs I searched.
- **The suite can fail:** the same BKREC passes after the restart and fails before it, with only the data changed.

## Documents

| Statement | Holds? |
|---|---|
| D-029: a passing report is unchanged, lines only on failure | Yes |
| D-029: two sorts, one merge, no table | Yes, for the COBOL |
| D-029: limits | Incomplete (M1, L1) |
| CONTRACT: steps not executed when BKREC is refused | Yes, same as the JCL |
| CONTRACT: "merged by sequence" | Not in five versions (M4) |
| RUNBOOK: meaning of the four kinds | Mostly (L2, L3, L5) |

## Acceptance criteria

| Criterion | Status |
|---|---|
| Compensating errors are rejected and prevent commit | Met offline. On MVS met with the older BKREXP; confirm with the acceptance run (M2) |
| Correct transfer, interest, fee, month end and restart pass | Met offline. MVS run in progress |
| Legacy and modern agree on behavior, reports and return codes | Met for all tested cases. Untested difference: M4 |
| New negative cases fail for the intended reason | Met for the five cases. The double posting is missing (M3) |
| No unrelated business rule changed | Met. BKPOST, BKINT, BKPRULE, BKPFEE, BKIRULE and BKRRULE are not in the diff. In the modern versions, available funds only moved to its own function |

## .NET-readiness verdict: PASS, with one condition

- **Changed rules:** BR-R05 and BR-R06 are new and documented. No change to rounding, codes, roles or restart. BKREC keeps RC 8.
- **Contracts:** CONTRACT.md, EXPREC and DETCTL are present and agree with the code.
- **Fixtures:** `tests/banking/detail` is synthetic, machine-readable and derived by hand.
- **C# batch version:** compatible on all 17 cases, apart from the golden masters still to be replaced.
- **Condition:** before C# is used as the base for .NET, fix M4 or record it as a known difference. Carry the M1 limit forward as a known gap, not as a required feature.

## Not verified

- MVS results of the committed version except `guards`; the online tests and the c3270 demonstration.
- Golden masters (reviewed separately; `golden.py` is not allowed for QA).
- The normal MVS. BKREXP and BKRACC must be built there, and BKREC rebuilt, before the new BKREC.jcl is used.
- More than 5,000 transactions, and the device type and free space of the WORK volumes.
- M1, M4, L3 and L4 come from reading the source, not from a run.
