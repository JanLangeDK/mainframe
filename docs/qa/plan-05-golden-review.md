# QA review of golden candidates for plan 05 (2026-12-30)

Reviewer: restricted `qa` agent (read-only, no MVS jobs submitted). Worktree branch plan-05 at e4ce047. Candidates in results/golden-candidates, all captured from MVS runs at commit e4ce047. Previous `post_once` master read from ebe9856; the other three are new.

**Verdict: ACCEPT case `post_once`, digest `0456db92c82c8a1f2b9ca616e2e3e0fc0df80102e774e71429168719fd0f5150`.**
**Verdict: ACCEPT case `commit_gate`, digest `3fd4df539dd7c613ee8888348f8c390cb4691672e24bd3550e8a1f5ce827e7ab`.**
**Verdict: ACCEPT case `commit_restart`, digest `985384a22397303d06e1b349e31325cc1d634507b8b6ac7d759faa0a9eb26737`.**
**Verdict: ACCEPT case `month_end`, digest `5db35ff3a496f59138d30b641d69d492007fc1768b8546f253537781e4181447`.**

Overall: PASS WITH FINDINGS. No finding blocks acceptance of the four masters. Finding 1 should be closed before plan 05 itself is accepted.

## Method
- I computed the digests with `shasum -a 256` on each manifest.json.
- All 58 report files were hashed. Every hash equals its manifest entry (58 OK, 0 failed).
- Figures were recomputed from REQUIREMENTS.md and the input files. I saw the expected files and reports in the same session, so this is a recomputation, not a blind derivation.
- For `commit_restart` I checked the history with my own awk checks against the input files, without project code. I did not re-run a full posting model. The previous review did that for the same input.

## Hand calculations
Base: 1001 C 1,500.00; 1002 S 25,000.00 at 2.5 %; 2001 C 50.00; 3001 C frozen 1,000.00. Sum 27,550.00.
Daily accrual of 1002: 25,000 x 0.025 / 365 = 1.71232876.. -> 1.712329 (R1).

**post_once (20270101, not month end)**
- One DEP of 100.00: 1001 1,500.00 -> 1,600.00. Posted 1, history 1, credits 100.00, debits 0.00.
- 1002 accrues 1.712329 once; nothing is capitalised. After = 27,550.00 + 100.00 = 27,650.00. All PASS, 0 exceptions.
- A second posting would give 1,700.00 and a second interest run 3.424658. The final dump shows 1,600.00 and 1.712329.
- WORK.HIST after the refused second BKPOST and HIST(0) after the close both hold exactly the one DEP.
- Compared with the previous master: the seven old reports are byte-identical. The only change is the added job 14 BKEXC and its report, which BR-O06 requires before a close.

**commit_gate**
- 20270131 (month end): DEP 100.00. INT = round(1.712329) = 1.71, discarded 0.002329. Credits 101.71.
- Start data loaded over the masters: after 27,550.00, expected 27,651.71. R01 FAIL, R02 and R03 PASS, RC 8.
- After the restart: 27,651.71 = 1,600.00 + 25,001.71 + 50.00 + 1,000.00. All PASS.
- Statements: 1001 1,500.00 -> 1,600.00; 1002 25,000.00 -> 25,001.71; 2001 50.00; 3001 1,000.00. 4 statements, BR-S02 PASS.
- HIST(0) after the close: DEP 100.00 / 1,600.00 and INT 1.71 / 25,001.71. BKCOMIT reports 2 records.
- 20270201 (no transactions): 27,651.71 before and after, accrued 1, no history, discarded 0.
- All generations at the end: the same two records. The month end was copied once and the empty day added nothing (BKCOMIT reports 0 records).

**month_end**
- 20261215: DEP 100.00, accrual 1.712329. After 27,650.00.
- 20261231: second accrual on the same balance: 2 x 1.712329 = 3.424658. INT 3.42, discarded 0.004658. After 27,650.00 + 3.42 = 27,653.42.
- The 16 skipped days earn no interest (BR-O07). One accrual would give 1.71, seventeen would give 29.11.
- Statements for 202612: 1001 1,500.00 + 100.00 (dated the 15th) = 1,600.00; 1002 25,000.00 + 3.42 = 25,003.42. BR-S02 PASS.
- 20270115: 27,653.42 before and after, accrued 1.
- Refusals: 20270101 after 20261215 (due month 202612); 20270201 and 20271231 after 20261231 (due month 202701).

**commit_restart (20270115)**

| Check | Result |
|---|---|
| History records | 5,076; BKPOST reports 5,076; the successful BKCOMIT reports 0005076 |
| Duplicates | 0 identical lines; 0 repeated date + sequence + sub-number |
| By type | DEP 1,806 + WDL 1,728 + XFO 768 + XFI 768 + FEE 6 = 5,076 |
| Posted transactions | 1,806 + 1,728 + 768 = 4,302 distinct ids, equal to BKPOST |
| Amount and type against transactions.txt | 5,070 of 5,070 non-fee records agree |
| Running balance from the start balances | 5,076 of 5,076 correct |
| Last history balance against the dump | 200 of 200 accounts equal |
| Totals from history | credits 5,505,038.97, debits 2,713,133.59, equal to BKPOST and BKREC |
| Balance equation | 2,912,842.10 + 5,505,038.97 - 2,713,133.59 = 5,704,747.48 |
| Exceptions | P01 122 + P02 369 + P03 207 = 698 distinct ids; none also in history; 4,302 + 698 = 5,000 |

The six reports also present in the accepted `volume` master are byte-identical to it.

Interrupted close, JOB08801:
- `IEC031I D37-04`, then `ABEND SD37`.
- `HERC02.BANK.HIST.G0002V00 DELETED`.
- SYSCTL shows 0 I/O operations in that step, so the day stayed open.

## Job order, RC and abends
| Case | Jobs | Highest RC other than 0 | Same as case.json |
|---|---|---|---|
| post_once | 19 | BKPOST 16: jobs 1, 3, 5, 8, 12, 16; BKINT 16: jobs 6, 11, 17 | yes |
| commit_gate | 43 | BKBKUP 16: 1, 3; BKCOMIT 16: 5, 8, 11, 14, 19, 21, 24, 26, 36; BKSTM 16: 7, 23, 32; BKREC 8: 13 | yes |
| commit_restart | 12 | job 7 BKCOMIT abend SD37 (intended); BKVAL 16: 8; BKCOMIT 16: 10 | yes |
| month_end | 25 | BKVAL 16: 8, 17, 18 | yes |

## Refusal reasons (all 28 RC 16 entries, read in the MVS job output)
"Not complete" = `DAY IS NOT COMPLETE: SEE BR-O06`. "Not in progress" = `DATE IS NOT THE DAY IN PROGRESS`. "Out of order" = `OUT OF ORDER OR ALREADY RUN: SEE BR-O05`. "Statements" = `NOT MONTH END, EARLY OR ALREADY RUN: BR-O06`.

| Case | Job | Number | Reason | State in SYSCTL | Intended |
|---|---|---|---|---|---|
| post_once | 1 BKPOST | 9081 | Not in progress | no day open | yes |
| post_once | 3 BKPOST | 9083 | Not in progress | no day open | yes |
| post_once | 5 BKPOST 20270102 | 9085 | Not in progress | 20270101 OPENED | yes |
| post_once | 6 BKINT | 9086 | Out of order | OPENED | yes |
| post_once | 8 BKPOST | 9088 | Out of order | POSTED | yes |
| post_once | 11 BKINT | 9091 | Out of order | INTDONE | yes |
| post_once | 12 BKPOST | 9092 | Out of order | INTDONE | yes |
| post_once | 16 BKPOST | 9096 | Not in progress | last completed 20270101 | yes |
| post_once | 17 BKINT | 9097 | Not in progress | last completed 20270101 | yes |
| commit_gate | 1 BKBKUP | 9083 | LAST GOOD VALIDATION IS NOT OF THIS DATE | no day open | yes |
| commit_gate | 3 BKBKUP 20270201 | 9085 | LAST GOOD VALIDATION IS NOT OF THIS DATE | no day open | yes |
| commit_gate | 5 BKCOMIT | 9087 | Not complete | OPENED | yes |
| commit_gate | 7 BKSTM | 9089 | Statements | POSTED | yes |
| commit_gate | 8 BKCOMIT | 9090 | Not complete | POSTED | yes |
| commit_gate | 11 BKCOMIT | 9093 | Not complete | INTDONE | yes, see finding 2 |
| commit_gate | 14 BKCOMIT | 9096 | Not complete | INTDONE | yes, see finding 2 |
| commit_gate | 19 BKCOMIT | 9101 | Not complete | INTDONE | yes, see finding 2 |
| commit_gate | 21 BKCOMIT | 9103 | Not complete (only statements missing) | INTDONE | yes |
| commit_gate | 23 BKSTM | 9105 | Statements | INTDONE | yes |
| commit_gate | 24 BKCOMIT 20270201 | 9106 | Not in progress | 20270131 INTDONE | yes |
| commit_gate | 26 BKCOMIT | 9108 | Not in progress | last completed 20270131 | yes |
| commit_gate | 32 BKSTM 20270201 | 9114 | Statements (not a month end) | INTDONE | yes |
| commit_gate | 36 BKCOMIT | 9118 | Not complete (only the reconciliation mark missing) | INTDONE | yes |
| commit_restart | 8 BKVAL 20270116 | 8802 | A DAY IS IN PROGRESS: RESTART OR COMMIT IT | 20270115 open | yes |
| commit_restart | 10 BKCOMIT | 8804 | Not in progress | last completed 20270115 | yes |
| month_end | 8 BKVAL 20270101 | 8818 | A MONTH END WOULD BE SKIPPED: SEE BR-O07 | last 20261215 | yes |
| month_end | 17 BKVAL 20270201 | 8827 | A MONTH END WOULD BE SKIPPED: SEE BR-O07 | last 20261231 | yes |
| month_end | 18 BKVAL 20271231 | 8828 | A MONTH END WOULD BE SKIPPED: SEE BR-O07 | last 20261231 | yes |

The four BKVAL refusals print their reason in the report, so the golden master freezes it. The other 24 are frozen only as RC 16.

## Run evidence
- Source runs: staging-a/banktest/20261230-132823.json, staging-b/banktest/20261230-132754.json, staging-c/banktest/20261230-132808.json. All four cases: commit e4ce047 without `-dirty`, `problems: []`, `ok: true`, 16 of 16 checks `match: true`.
- Step messages of the four cases: 28 COND CODE 0016, one 0008 (BKREC), one abend SD37, the rest 0000.
- Skipped steps: only those behind a refused CHECK, and DONE of the failed BKREC (JOB09095). In the refused jobs no step after CHECK ran, so no dataset was touched.
- No IKF message and no `NOT CATLGD` in any job file of these runs.
- BKORULE was compiled at 13:23 on all three staging systems: COB RC 4, only IKF4072I warnings (known benign), LKED RC 0. BKCTL, BKVAL and BKCOMIT on staging-a also show only IKF4072I.
- Unit tests in the worktree: 143 run, OK. `analyse.py --check`: up to date.

## Re-check of the changes since 89f43ee
| Change | Result |
|---|---|
| BKLOADM step CHECK, COND=(0,NE) on all five later steps | Correct. A refusal runs nothing. JOB09117: CHECK, SRTACC, SRTCUS, LOAD, DEFINE, DUMP all RC 0. The mark is cleared before the masters change, so a failed load also needs a new BKREC |
| Function RELOAD | Correct. BKORULE allows it always except with an empty SYSCTL; BKCTL clears only SC-RECON. `NEXT SENTENCE` goes to GOBACK. Proved by commit_gate jobs 33 to 36: reconciliation and exceptions had passed, only the reload came between, and the close was refused |
| CHECK-MONTH, year end | Correct. 12 + 1 = 13 fits PIC 9(2), then month 1 and year + 1. Tested on MVS: 20261231 -> 20270115 allowed, 20271231 refused, so the year is compared too |
| CHECK-MONTH, leap February | Correct by reading only. BKDATE: 20280228 is not a month end (due 202802), 20280229 is (due 202803), 21000228 is |
| CHECK-MONTH, last date 00000000 | Correct. The check is skipped; tested by month_end job 1 (20261215) |
| F4, python-direct VALIDATE | Fixed: VALIDATE no longer records anything |
| F3, `NOT CATLGD` as job failure | In parse.py with a unit test; RUNBOOK text present |

**Contract and modern versions.** CONTRACT.md describes RELOAD, its NOT EXECUTED steps and BR-O07 as the COBOL does. The code of all six versions implements the same rule in the same order.

| Version | Cases run here | Result |
|---|---|---|
| python-direct, csharp-semantic, java-semantic | all 16 | 16/16 |
| python-semantic, python-architectural, rust-semantic | month_end, commit_gate | 2/2 each |

The runner has no golden master for these four cases yet, so I compared report hashes with the candidates myself. Every report is byte-identical:
- csharp-semantic: all four cases
- java-semantic: commit_gate, commit_restart, month_end
- python-direct: commit_restart

## Findings
1. **Medium: no full MVS suite at e4ce047.** The newest acceptance run (results/acceptance/20261230-124249) is older than the BKORULE and BKLOADM changes. BR-O07 can refuse dates in any multi-day case, and I found no MVS or online run of the other cases at this commit. The three modern versions that pass 16/16 suggest that the batch cases are unaffected; that says nothing about the online tests.
2. **Medium: the exceptions mark is never tested alone.** At commit_gate job 19 both exceptions and statements are missing. If the condition `SC-EXCEPT NOT = 'Y'` were removed from CHECK-COMMIT, every step of all four cases would still give the same result. In jobs 11 and 14 the reconciliation mark is likewise not the only one missing, but job 36 isolates it. Suggested test: BKCOMIT on 20270201 after BKREC and before BKEXC.
3. **Low: leap February in CHECK-MONTH has no test.** Neither 20280228 -> 20280301 (refuse) nor 20280229 -> 20280301 (allow) is tested, on MVS or in the unit tests.
4. **Low: BKLOADM followed by a new BKREC can still pass.** By reading: BKREC compares balances only. If the loaded balances add up to the backup total (for example a first day without movements), the accruals of the day are lost and the day can be closed. BKLOADM is documented as test environment only.
5. **Low: 24 of the 28 refusals are frozen without their reason.** Known and accepted as F6. The table above is the evidence for this capture only.
6. **Low: README of the modern versions says "16/16 cases, golden match".** For these four cases this becomes true only after acceptance (F7).
7. **Low: BR-O07 in BKBKUP is not tested.** Only BKVAL refuses in month_end. BKBKUP uses the same BKORULE paragraph.
8. **Info: the header comment of BKCTL still says BR-O02..O06.**
9. **Info: `source` in the manifests names the temporary worktree.** As noted in the plan 04 review.

## State of F1 to F8
| Finding | State here |
|---|---|
| F1 | Closed by BR-O07; tested in month_end |
| F2 | Closed; tested in commit_gate job 36 |
| F3 | Closed as documented; the manual repair was not exercised |
| F4 | Closed |
| F5 | Closed for the 5,076 records and the list of all generations; finding 2 remains |
| F6, F8 | Accepted, unchanged |
| F7 | Open until the masters are accepted |

## .NET-readiness verdict
PASS. Both conditions of the earlier review (F1 and F2 in the six versions) are met. csharp-semantic passes 16/16 and its reports for these four cases are byte-identical to the MVS candidates. Run it again after acceptance so that the runner itself shows the golden match, and add the test of finding 2 before more code depends on the close rule.

## Not verified
- The other MVS cases and the online tests at e4ce047 (finding 1). `regress.py` was not run because it submits MVS jobs.
- That every load module on the staging disks matches e4ce047. The compiles ran at 13:23, before the commit at 13:26. I compared the listing of CHECK-START and CHECK-MONTH on staging-c with the commit; on staging-a and staging-b I only confirmed that the new names are present.
- The compiler warnings of BKCTL, BKVAL and BKCOMIT on staging-b and staging-c.
- Accruals after the month ends: commit_gate and month_end have no BKDUMP after the last day. By hand 25,001.71 gives 1.712446 and 25,003.42 gives 1.712563 a day; no report shows them.
- The exception report of commit_restart line by line: only totals, distinct ids and its identity with the accepted `volume` master.
- A refused BKLOADM (empty SYSCTL) on MVS: by reading only.
- The user's approvals behind D-027 and D-028: known only from the documents.
