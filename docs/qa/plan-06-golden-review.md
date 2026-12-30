# QA review of golden candidates for plan 06 (2026-12-30)

Reviewer: independent QA agent, read-only, no MVS jobs submitted. Commit reviewed: 9d27c8d (branch plan-06). COBOL fixes are in b84a69e; `git diff --stat b84a69e HEAD` shows only `scripts/mflib/golden.py` and the removed masters after it.

**Verdict: ACCEPT case `detail`, digest `84464058ceb9be6e0eede9f71173a9959c78d8e9f08825303024c6ca4d3d6d7d`.**

**Verdict: ACCEPT case `failures`, digest `21a773fa9cb4f950f788238270be36a6f22362d8973b91f3558cc57d11ac9f99`.**

**Verdict: ACCEPT case `restart`, digest `63c56f398fd39522328706b7057583c85cd06dfc29eccec70753404e5ccf8853`.**

**Verdict: ACCEPT case `commit_gate`, digest `d84d7fa578479611f3269ce1efbff0d52a2e8e76a5857a7713766cf0866eb18a`.**

Overall: **PASS WITH FINDINGS**. No finding blocks acceptance of these four masters. Open: M3 in part, and N1-N3 below.

## 1. Evidence for the candidates

Digests are sha256 of each `manifest.json`, computed with `shasum`.

| Check | detail | failures | restart | commit_gate |
|---|---|---|---|---|
| Source run | staging-a 20261230-141705 | staging-b 20261230-141513 | staging-b 20261230-141611 | staging-c 20261230-141523 |
| Commit in manifest and run file | 9d27c8d, no -dirty | same | same | same |
| Run file | `problems: []`, `ok: true`, no `"match": false` | same | same | same |
| Report files, hash equals manifest | 55 of 55 | 28 of 28 | 11 of 11 | 23 of 23 |
| Jobs; order and RC against case.json (by reading) | 85, agree | 39, agree | 15, agree | 43, agree |
| Abends in manifest | none | none | none | none |

- **Runtime errors:** a search of all staging job outputs stamped 14:10 to 14:19 for `IKF9`, `AB S`, `AB U` and `JCL ERROR` found nothing in the jobs of these four runs. It hit two other jobs, see N3.
- **Compiled programs:** BBREXP, BBRACC and BBREC were built on all three copies at 14:08, after b84a69e (14:07). The BBRACC listings contain CHECK-ALLOWED; the earlier builds do not. On staging-a the step RCs are CPY 0, COB 4, LKED 0.
- **Compiler warnings:** only IKF4072I (known benign) in the three programs, plus two IKF5011I in BKREC (cards 307 and 310). I did not trace the bounds of those two fields.

### Difference from the old masters
Old masters were read from the main checkout, which is clean and on `main` (2556829).

- **restart:** only `07-BKREC.txt`, five added BR-R05 lines.
- **commit_gate:** only `13-BKREC.txt`, the same five BR-R05 lines.
- **failures:** only `11-`, `23-` and `33-BKREC.txt`. Added lines are BR-R05 (all three) and BR-R06 (23 only). No old line changed or disappeared.
- **Manifests:** in all three, only commit, source, job numbers and the hashes of these files differ.
- **detail:** new case, no old master.

## 2. Calculations by hand

### 20270103 (posted against status and funds)
- **Start:** 1001 1,500.00 (C, limit 500.00), 1002 25,000.00, 2001 50.00, 3001 1,000.00 (frozen). Sum 27,550.00.
- **After the backup:** masters are loaded with 3001 active and limit 10,000.00 for 1001.
- **Posting:** SEQ 1 DEP 10.00 to 3001 gives 1,010.00. SEQ 2 WDL 9,000.00 from 1001 gives -7,500.00, then fee 25.00 gives -7,525.00.
- **Totals:** credits 10.00, debits 9,025.00, after 27,550.00 + 10.00 - 9,025.00 = **18,535.00**. R01 to R03 pass.
- **BR-R05 passes:** the backup plus the same movements gives the same balances and accruals. Two accounts accrue: 1001 (7,525.00 x 0.18 / 365 = 3.710959) and 1002 (25,000.00 x 0.025 / 365 = 1.712329). BKINT shows ACCRUED 2.
- **BR-R06 fails with 2:** 3001 is frozen in the backup; 1001 had 1,500.00 + 500.00 = 2,000.00 available, less than 9,000.00. The fee is not an error. First: `RULE ACCOUNT 0000001001 SEQ 000002 ID D00000000009`.
- **After restart:** both rejected, credits and debits 0.00, after 27,550.00, all pass. BKEXC lists P02 for 3001 and P03 for 1001.

`04-BKPOST`, `05-BKINT`, `06-BKREC`, `09-BKPOST`, `11-BKREC` and `12-BKEXC` agree.

### 20270109 (transfer posted twice)
- **Start:** 1001 1,100.00, 1002 25,400.00, 2001 50.00, 3001 1,000.00. Sum 27,550.00.
- **Posted:** two transfers of 100.00, so 1001 900.00 and 1002 25,600.00; credits and debits 200.00 each; R01 to R03 pass.
- **Asked for once:** 1001 1,000.00 and 1002 25,500.00.
- **BR-R05 fails with 2:** first 1001, expected 1,000.00, found 900.00.
- **BR-R06 fails with 2 EXTRA:** first 1001 SEQ 000002 ID D00000000007.

`82-BKPOST` and `85-BKREC` agree. This day has no restart and stays open.

### Other days of detail
| Day | BR-R05: accounts, first (expected / found) | BR-R06: count, first |
|---|---|---|
| 20270104 | 2, 1001 (1,400.00 / 1,300.00) | 2, DIFFERS 1001 |
| 20270105 | 2, 1002 (25,200.00 / 25,100.00) | 2, MISSING 1002 |
| 20270106 | 1, 1002 (25,300.00 / 25,200.00) | 2, DIFFERS 1001 |
| 20270107 | 2, 1001 (1,200.00 / 1,100.00) | passes |
| 20270108 | 2, 1001 (1,100.00 / 1,200.00) | 3, REJECT 1001 |

R01 to R03 pass on every one of these days, which is the purpose of the case. The reports agree.

### failures, restart, commit_gate
- **Masters reloaded** (failures 11, commit_gate 13): 1001 expected 1,600.00, found 1,500.00; 1002 expected 25,001.71, found 25,000.00. 2 accounts.
- **Masters reloaded in restart** (07): 1001 expected 1,600.00, found 1,500.00. 2 accounts.
- **Posting and interest not run** (failures 23): balances equal at 25,001.71, the accrual of 1002 is missing, so 1 account. The history still holds the two movements of the day before, so 2 EXTRA, first 1001 S00000000001.
- **Interest not run** (failures 33): accrual of 1002 missing, 1 account. No movement was due, so BR-R06 passes.

## 3. Refusals (RC 16), reasons read in the job output

| Case | Jobs | Reason |
|---|---|---|
| detail | BKCOMIT 9696, 9710, 9723, 9736, 9749, 9762, 9775 | DAY IS NOT COMPLETE: SEE BR-O06, one per bad day |
| failures | BKVAL, third and fourth | INVALID BUSINESS DATE (20290229, 21000229) |
| failures | BKPOST 9687, BKINT 9701 | OUT OF ORDER OR ALREADY RUN: SEE BR-O05 |
| restart | BKPOST 9726 | OUT OF ORDER OR ALREADY RUN: SEE BR-O05 |
| commit_gate | BKBKUP 9306, 9308 | LAST GOOD VALIDATION IS NOT OF THIS DATE |
| commit_gate | BKCOMIT 9310, 9313, 9316, 9319, 9324, 9326, 9341 | DAY IS NOT COMPLETE: SEE BR-O06 |
| commit_gate | BKCOMIT 9329, 9331 | DATE IS NOT THE DAY IN PROGRESS |
| commit_gate | BKSTM 9312, 9328, 9337 | NOT MONTH END, EARLY OR ALREADY RUN: BR-O06 |

That is 7, 4, 1 and 14 refusals, all intended by the cases.

## 4. State of the earlier findings

| Finding | State | Basis |
|---|---|---|
| M1 status, funds and reject reasons not tested | Closed | CHECK-ALLOWED and CHECK-REJECT in BKRACC; day 20270103 on MVS; same logic read in all six modern versions |
| M2 evidence from a clean commit | Closed for these four cases | Section 1. A full acceptance run is still needed, see N2 |
| M3 missing negative tests | Partly closed | Double posting and RULE added. Rest in N1 |
| M4 duplicate reject | Closed in code, not tested | One-to-one merge by sequence read in all six versions; EXPREC leg 0 in COBOL |
| L1 limits of the check | Closed | Written in D-029 and BR-R06 |
| L2, L3, L5 documentation | Closed | REQUIREMENTS, D-029, RUNBOOK and CONTRACT read |
| L4 DETCTL initialisation | Closed | `MOVE SPACES TO DET-REC`; python-direct fails on an empty DETCTL |
| L6 BKFIXV confirmation | Closed | Unit test covers `bank run BKFIXV` and `obank run BKFIXV` |
| L7 README "17/17, golden match" | Open until acceptance | True only once these masters are accepted and the suite has run again |

### False alarms from RULE
None found by reading:
- A fee that goes beyond the limit and interest are exempt (WS-ALLOWED is set to 'Y').
- A credit needs no funds.
- The receiving side of a transfer must be active, as posting requires (BR-P02).
- Funds are tested on the running expected balance before the movement, in sequence order, as posting does. The limit counts only for type C.
- Status and limit come from the backup. The only job I know of that changes them between BKBKUP and BKREC is BKLOADM, and that is an error the check should report.
- After a first error in an account, later errors in that account can be consequences. The RUNBOOK says so.

The offline runs in section 5 gave no RULE on any good day.

## 5. Offline checks run at 9d27c8d

| Check | Result |
|---|---|
| Unit tests | 143 run, OK |
| `analyse.py --check` | up to date |
| csharp-semantic, all cases | 17/17 pass; 13 golden match, 4 have no master yet |
| python-direct: detail, volume, fee_days, month_end, collation, posting, failures, restart, commit_gate | 9/9 pass |
| java-semantic, rust-semantic, python-semantic, python-architectural: detail and failures | 2/2 pass each |

**The suite can fail:** detail contains seven deliberately wrong days. On each one BKREC ends with RC 8 and BKCOMIT is refused, while R01 to R03 pass.

## 6. New findings

- **N1 (medium, rest of M3):** these branches have no negative test in `detail` or `failures`:
  - wrong or missing FEE
  - wrong or missing INT or ODI
  - account on one side only
  - movement for an unknown account
  - P03 although funds were available
  - duplicate reject

  By reading they are correct and equal in all versions, but an error there would not be noticed.
- **N2 (medium, process):** the newest folder in `results/acceptance` is 20261230-135604, before b84a69e. I saw no full acceptance run with the final programs. Run it after the masters are accepted, before plan 06 is closed.
- **N3 (low, outside this review):** OBEXTR jobs 9744 and 9746 on staging-b (14:17) match the error search; 9744 ended with `JOB FAILED - JCL ERROR`. They ran after the restart case and belong to the online pilot. I did not check whether a test causes this on purpose.

## 7. .NET-readiness verdict

**Ready for the reconciliation part, once N2 is done.** BR-R05, BR-R06 and D-029 define the checks and their limits, and the C# version matches every expected file in 17 of 17 cases. N1 should be closed before the C# version is relied on for those branches, because the shared tests do not compare them.

## 8. Not verified

- No MVS job was submitted; MVS results come from the stored job outputs and reports.
- The branches in N1 were checked by reading only.
- Job order and RCs were compared with case.json by reading, not by a script.
- java, rust, python-semantic and python-architectural were not run on the other 15 cases; python-direct not on the other 8.
- Volume and run time of the new checks on MVS at this commit.
- Online pilot (OBANK) with the new BKREC.
