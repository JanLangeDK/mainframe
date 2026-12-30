# Plans 14 to 16: independent QA review

Reports of the independent reviewer, unchanged except for paths of temporary folders.

## Round 1

# QA of plans 14, 15 and 16 (read-only)

| Plan | Verdict |
|---|---|
| 14 | PASS WITH FINDINGS |
| 15 | PASS WITH FINDINGS |
| 16 | PASS WITH FINDINGS (screen capture, scope item 4, not delivered) |

I found no wrong amount, no rights leak and no double posting. For all three, final acceptance waits for the `refresh` result, the common acceptance suite and the closing documents.

**Tests**
- Unit tests in p16: 155, OK. For p14 and p15 my output was cut before the verdict, so they are not confirmed.
- History 26/26, demo 34/34.
- `o16-status.log` was still running when I last looked. Every `status` check through B03 had passed, with no FAIL. `refresh` had no result yet.
- Compiler warnings: only IKF4072I, plus one IKF5011I in each of OBPUB and OBCUS. In OBPUB it is `MOVE HI-BALANCE`, bounded by REQUIREMENTS §2. I did not trace the OBCUS one. The KIKPPCOB RC 2 for OBOPS is unexplained in the log.

**The two old status failures: both were wrong expectations. I agree.**
- BKCOMIT-JOB02532: CHECK RC 16, `COMMIT - STEP WAS NOT EXECUTED`, `REFUSED: DAY IS NOT COMPLETE: SEE BR-O06`.
- List R showed the nine printed lines of 20261203 exactly, then 20261202. Newest first is the design.

**Values recomputed by hand, all correct**
- 1001: 1500 - 100.50 + 20 = 1419.50.
- Interest of 1002: 1.719212 + 2 x 1.717842 = 5.154896, so 5.15; balance 25,085.65.
- 2001: limit 50 + 1000, so 1050.01 is P03.
- Demo: 1,474.50 and 25,102.22; pending out 125.50.

## Plan 14
**Criteria**
- View results matching the batch: met. BKSTM-JOB02465 and BKEXC-JOB02445 agree with the screens I read.
- No financial change: met (H5). `refresh` is open for the closed view.
- Teller rights: correct in code and test. Role and account are checked on every page; others' rejects are hidden.

**Findings**
1. **Medium: online lists can differ from the batch unnoticed.** `onlinetest.py:840` claims every line is compared; it is not.
   - Page 1 of the history checks only the first 12 characters of each line (`teller_reads`).
   - Exceptions are compared with the report only for a day with none (`[:2]`). For the day with rejects, only the amounts and total are checked.
   - Scenario: OBPUB moves a wrong balance or reason into a line, and the suite stays green.
2. **Medium: an incomplete REPORTS file opens the view.** OBVIEW compares accounts and customers, not REPORTS. OBPUB also ends RC 0 when the statement or reconciliation report is of another period (`PUBLISH-STATEMENTS`, `PUBLISH-RECONCILIATION`). Scenario: a LOAD that ends RC 0 but is short, the case plan 08 tests for accounts, gives missing history with the view OPEN.
3. **Medium: REPORTS only grows, and there is no job to enlarge it.** `RUNBOOK.md:104-106` says "copy, delete, define, as in OBPENDX", so the operator must write JCL while all screens are closed. The day itself is already committed.
4. **Low: the 60-page limit can hide the end of a list.** A statement or one day's exceptions above 900 lines cannot be read to the end; "TYPE AN EARLIER DATE" does not help (`OBHIS.cbl`, CHECK-INPUT).
5. **Low: owner lookup fails open.** If the request is not in PENDING, RP-USER is blank and every teller with the account sees the reject (`OBPUB.cbl`, FIND-OWNER). I found no normal path to this.
6. **Low: D-037 is incomplete.** The exception list also omits to-account, channel and text.

## Plan 15
**Criteria**
- Display matches batch evidence, unauthorized access fails closed: met.
- Day without JCL editing, no bypass: met. Nothing is started from the screen.

**Stale data:** sound. The queue is read first, and the session holds SYSCTL, which every job that changes it needs `DISP=OLD`. One low gap: the DELETEQ response is ignored (`KEEP-CONTROL`). If it failed other than "not found", the second look in a session could show an old record.

**Findings**
1. **Low: the shown command cannot be typed.** `OBANK.PY RUN OBDONE 20261203 (AS --DATE)`; typed literally it is refused.
2. **Low: "IN THIS OR THE NEXT MONTH" is too wide (BR-O07).** After 20261203 January is refused; after 20261231 December is.
3. **Low: states not tested:** OPENED, POSTED, INTEREST, RESTORE, and STATEMENTS MADE = YES before a month-end commit.
4. **Low: a failed reconciliation is not visible online.** List R is filled only by OBDONE, after commit.
5. **Low: RUNBOOK text is misplaced** under "Customer copy (D-035)".

## Plan 16
**Criteria**
- Two runs, same expected outcome: met by automation. No person has played it in c3270.
- Skills: commands exist; reset and day are user-invoked and ask first.

**Findings**
1. **Medium: wrong recovery advice in front of an audience.** `PRESENTER.md:32` always says `--restart`. `DEMO.md` correctly separates three cases: before the day is opened, run `day` again; later, `--restart`; only OBDONE, `run OBDONE --date`. Scenario: OBDONE fails, the presenter restarts, and it is refused because the day is closed. Safe, but a dead end.
2. **Medium: no screens captured.** `docs/online/screens/` is unchanged, and `1-menu.png` shows options 1 to 3 while the menu has 8.
3. **Low: PRESENTER does not say the HERC01 password is needed** (step 10).

## Restart, space, month end
- OBDONE can be repeated: same keys, REPRO REPLACE, and VIEW depends on every earlier step. The stops at PUBLISH and LOAD are in the open `refresh` run.
- SORT allocates its work files itself (IER076I). OBDONE-JOB02468 loaded 87 of 87 lines at month end.
- Only one month end was tested. Two months of statements, and the change to January, were not.

## .NET-readiness gate
**PASS on content for all three; the record is still missing.**
- No batch program, batch JCL, batch copybook, C# code or banking test changed, so the batch contract is unchanged.
- Rules and hand-made values are in `history.json`, `status.json` and `demo.json`; platform limits "not to copy" are in `STATUS.md`.
- I did not rerun the C# or other modern versions.
- Handoff, evidence manifest and QA record are not in these commits.

## Not checked
`refresh` result; the common acceptance suite; deployment on the normal MVS and the one-time upgrade (OBRPTIN); full volume; `main`, `guards` and other older scenarios with the new menu; a real c3270 walkthrough; p14 and p15 as separately built systems (the MVS evidence is for the combined p16 tree).

## Round 2

# QA round 2: plans 14, 15 and 16 (read-only)

| Plan | Commit | Verdict | .NET-readiness gate |
|---|---|---|---|
| 14 | 05b8f47 | PASS WITH FINDINGS (low only) | PASS on content, record to be written |
| 15 | b6cf0a5 | PASS WITH FINDINGS (low only) | PASS on content, record to be written |
| 16 | a886a70 | PASS WITH FINDINGS (low only) | PASS on content, record to be written |

No high or medium finding remains. These verdicts cover code, tests and documents. Acceptance still needs the full suite to pass, plus the handoff, manifest and QA record for each plan.

## Evidence
- **Same content:** the runs were made at 7ebf13e. `git diff 7ebf13e a886a70 -- banking scripts tests .claude` is empty; only documents and pictures differ.
- **Results:** `results.json` shows 142, 81 and 34 checks ok, none failed.
- **Unit tests:** p14 151, p15 152, p16 155, all OK. This closes the gap I reported in round 1.
- **OBVIEW compile:** only IKF4072I, known benign.

## Plan 14
| Round 1 finding | Now |
|---|---|
| Lists could differ from the batch unnoticed | Closed. Every posted history line of 1001, 1002 and 2001 is compared with the printed statement, and every exception line of all three days with BKEXC. |
| Incomplete REPORTS opened the view | Closed. OBDONE-JOB04699: LOAD RC 0, VIEW RC 16, `ONLINE HISTORY IS INCOMPLETE`. The view stayed closed. |
| No job to enlarge REPORTS | Closed. OBRPTX and OBRPTR ran, including a stop between delete and rename; the lines were the same afterwards. |
| Page limit message | Closed for S and X by reading the code; not tested. |
| D-037 text | Closed. |
| Owner lookup fails open | Mostly closed, see 1. |

**Remaining, all low**
1. **A request that is found but has a blank owner is still shown to every teller with that account** (`OBPUB.cbl`, FIND-OWNER: only INVALID KEY gives `?`). OBXFR treats a blank owner as nobody's. Scenario: a pending request without an owner, for example recorded before owners existed, is rejected by the batch.
2. **OBPUB still ends RC 0 when the statement or reconciliation report is of another period.** OBVIEW proves only that what OBPUB made was loaded. BR-O06 makes this unlikely in normal operation; an upgrade in the middle of a day is the realistic case.
3. A single day with more than 900 history lines for one account still gets "TYPE AN EARLIER DATE", which cannot reach the rest of that day.

**Criteria:** both met. Results match batch output, and viewing changes nothing (H5).

## Plan 15
All round 1 findings are closed:
- The screen shows `OBANK.PY RUN OBDONE --DATE 20261203`.
- "NEVER SKIP A MONTH END" agrees with BR-O07.
- Opened, posted, interest stopped, restore stopped and statements made were reached by real jobs and compared with the control record.
- The DELETEQ response is checked. This is by reading; no test forces that error.
- A failed reconciliation is still not visible as such online, but the screen and RUNBOOK now say so. I accept that as a documented limit.

**Second month end, by hand**
- December: 3 x (25010.00 x 0.025 / 365) = 5.139, so 5.14 and 25,015.14.
- January: 25015.14 x 0.025 / 365 = 1.7134, so 1.71 and 25,016.85.
- The screen shows exactly these values, also after the stopped interest and restore, so nothing was posted twice.

**Remaining, low**
1. **Those amounts are not asserted.** The status scenario checks balances only up to 20261203; after the month ends it checks only `PERIOD`. A double interest after the restore would not fail this test. Add 25,015.14 and 25,016.85 to `status.json`.
2. If a day fails before BKBKUP, option 8 says READY FOR THE NEXT DAY and does not show that requests were already extracted.

**Criteria:** both met.

## Plan 16
- **Restart advice:** closed. The three cases agree with DEMO.md.
- **Pictures:** closed. All ten exist. I viewed five (1, 7, 8, 9, 10): current menu, synthetic data, no credentials.
- **HERC01 password:** closed.

**Remaining, low**
1. PRESENTER says option 8 "says it too" for all three cases. For a failure before BKBKUP it does not (plan 15, item 2).
2. The `obank.py` help still says `--restart` is for a failure "in or after BKBKUP"; PRESENTER and DEMO say to run `day` again when BKBKUP itself was refused.
3. The new pictures show a transfer-only story (1001 at 1,399.50), not the PRESENTER amounts (1,474.50). They fit DEMO.md, so do not use them as the expected screens of the walkthrough.

**Criteria:** two controlled runs with the same expected outcome are met by automation. "A human can complete the demo" is supported by the documents, but nobody has been observed doing it.

## .NET-readiness gate, for all three
- No batch program, batch JCL, batch copybook, modern implementation or banking test changed (empty diff c47cb83 to a886a70), so the batch contract is unchanged.
- **14:** rules and hand-made values in `history.json`; publication rule and visibility rights in D-037.
- **15:** state model in `status.json` and D-038. The second month end is only in prose in EXPECTED.md, without amounts.
- **16:** end-to-end case in `demo.json`.
- Platform limits "not to copy" are in STATUS.md.

## Not checked
- The full acceptance suite: no finished run for these commits was there when I looked.
- The C# and other modern versions: not rerun.
- p14 and p15 as separately built systems: MVS evidence exists only for the combined tree.
- The normal MVS: deployment, the one-time OBRPTIN upgrade, and room on TSO001 for OBRPTX at its default size.
- Large volume: a full REPORTS file, lists near 60 pages, OBVIEW run time with many lines.
- A manual c3270 walkthrough and the skills in actual use.
- Pictures 2 to 6.

## Round 3

# QA final round: plans 14, 15 and 16 (read-only)

| Plan | Commit | Verdict | .NET-readiness gate |
|---|---|---|---|
| 14 | 033a1b6 | **PASS**, two low items open | PASS |
| 15 | 71300a3 | **PASS**, one low item open | PASS |
| 16 | e358efb | **PASS** | PASS |

Nothing found blocks acceptance. The acceptance records for 14, 15 and 16 are not in the tree yet and must be written, including the .NET gate and the open items below.

## Evidence
- **Full suite** `20261230-203609`, commit 6b8d124, not dirty: all 39 suites exit 0. This includes history 37/37, status 83/83, demo 34/34 and refresh 105/105.
- **Recovery** (`r18f.log`): 117/117, no FAIL.
- **Tested build:** the last OBPUB build on copies a, b and c (20:34:55, before the suite) contains the corrected source.
- **Unit tests**, rerun by me in p18g: 175, OK.

## Round 2 findings
| Finding | Now |
|---|---|
| Blank owner shown to every teller | Closed in code: `IF RP-USER = SPACES MOVE '?'`. Not tested, see 3. |
| Reconciliation report of another day gave nothing | Closed for the reader: list R says `NO RECONCILIATION WAS KEPT FOR THIS DAY`. RUNBOOK now requires no day in progress for the OBRPTIN upgrade. The new line itself is not tested. |
| Month-end balances not asserted | Closed. 25,015.14 and 25,016.85 are in `status.json`, equal my own calculation, and passed after the stopped interest and restore. |
| PRESENTER on option 8, `obank.py` help | Closed. |
| Pictures show the DEMO.md story, not the PRESENTER amounts | Accepted; they are linked from DEMO.md only. |

## Remaining, all low
1. **Plan 14, left open on purpose:** more than 900 lines in one day for one account cannot be read to the end online. List it in the record.
2. **Plan 15, left open on purpose:** READY is shown for a day that failed before the backup. PRESENTER says so. List it in the record.
3. **Plan 14:** no test rejects a request that has no owner, so removing that new line would not fail the suite. One rejected OBVOLG request, looked at by the teller, would cover it.

## .NET-readiness gate
- No batch program, batch JCL, batch copybook, modern implementation or banking test changed from c47cb83 to e358efb.
- The full suite ran all six modern versions, C# included, and all passed.
- Rules and hand-derived values are in `history.json`, `status.json`, `demo.json` and EXPECTED.md; decisions in D-037 and D-038; platform limits "not to copy" in STATUS.md.

## Not checked
- The normal MVS: deployment, the one-time OBRPTIN upgrade, and room on TSO001 for OBRPTX at its default size.
- A person doing the walkthrough in c3270, and the four skills in actual use.
- Large volume: a full REPORTS file, lists near 60 pages, OBVIEW run time with many lines.
- Plans 14 and 15 as separately built systems; MVS evidence is for the combined tree.
- Plans 17 and 18, which are in the same tree but outside this review.
- Individual job outputs of this last run, apart from the OBPUB builds; I relied on the suite logs and exit codes.
