# QA review of plan 08 (2026-12-30)

**Overall verdict: PASS WITH FINDINGS.** The design works. At all five injected stops on MVS the teller saw only CLOSED, repeating OBDONE restored the correct view, and nothing was posted twice. I found no way to a mixed view in the failures that were tested. By reading, one job-control gap could open a mixed view (M2).

Open before acceptance:
- The `refresh` suite is red, 56/57. The failing check has a wrong expected exit code; the program is right (M1).
- The JCL gap in OBDONE (M2).
- A false label on the inquiry screen after BKCOMIT (M3).
- The .NET hand-over is incomplete (M5).

**Reviewed:** commit e0510b0. The worktree changed during the review: `scripts/onlinetest.py`, `docs/online/DEMO.md` and the new `banking/online/jcl/OBVERFY.jcl` are uncommitted. I reviewed these too. The COBOL and OBDONE are as committed. I ran no MVS jobs.

**MVS evidence read** (under `/Users/janlange/mainframe/mainframe-lab/results/`):

| Scenario | Evidence | Result |
|---|---|---|
| main | `staging-b/online/20261230-145831` | 59/59 |
| extract + concurrent | `staging-c/online/20261230-145831` | 42/42 |
| refresh, first run | `staging-a/online/20261230-145831` | stopped: OBLIST abended S03B |
| refresh, second run (changed test) | `staging-a/online/20261230-150023` | **56/57** |
| guards | no run with this build found | not run |

## Findings

### Critical / High
None.

### Medium

**M1. The refresh suite fails: wrong expected exit code.** `scripts/onlinetest.py:496`
- The check "no extract for the next day meanwhile" wants 2 (`jobs.FAILED`) and got 1.
- OBEXTR did refuse correctly. JOB00381: `EXTRACT RC=0016`, message `OBEXTR REFUSED: RUN OBDONE FOR 20261202`.
- EXTRACT is the last step, so nothing is skipped, and `jobs.exit_code` returns 1 (RC > 4), not 2.
- Suggestion: check the message and its date as well as the code. Do not just change 2 to 1.

**M2. OBDONE can refresh balances without OBSTAT having run.** `banking/online/jcl/OBDONE.jcl:15,27,35`
- STAT has `COND=(0,NE)`; REFRESH and VIEW have `COND=(4,LT)`. If VERIFY ends with RC 1-4, STAT is skipped but REFRESH and VIEW still run.
- *First run of the day:* the new balances are copied and no mark is set. OBVIEW refuses (the control record has the older date), but the view was never closed. The teller sees a balance that contains the transfer next to `IN BATCH`, labelled with the older day.
- *Repeat after a stop inside OBSTAT:* the mark and date are already there and the copy equals the master, so OBVIEW **opens** the view with requests of that day still E.
- This is by reading. Every VERIFY I saw ended RC 0, also after the S001 abend, so I do not know whether RC 4 occurs in practice.
- The REFRESH condition is older than this plan, but the plan's guarantee depends on it.
- Suggestion: make REFRESH and VIEW also depend on VERIFY being 0. OBVIEW could also refuse while a request of the day is still E.

**M3. After BKCOMIT and before OBDONE, the inquiry says something false.** `banking/online/bms/OBSINQ.bms` (constant beside BAL), `banking/online/cobol/OBINQ.cbl:212-213`
- The screen saved in the V00 check (`staging-a/online/20261230-145831/02-HERC02-inquiry-0000001001.txt`) shows `1,500.00   AFTER THE LAST COMPLETED BATCH DAY`. Day 20261202 was already completed and 1001 was 1,490.00.
- Balance and status are consistent (`IN BATCH`), but the old balance is presented as the latest.
- The new date line is missing here because the control record has no date yet. On later days it names the older day and contradicts the constant.
- This state lasts as long as OBDONE is not run. A completed day without online requests does not even block the next extract.
- Suggestion: remove the constant or change it to neutral text, and always show the date line, for example "START DATA" when blank.

**M4. The refresh test does not prove the documented repair after an abend, and its stop checks are weak.** `scripts/onlinetest.py:490-495`
- The operator is told to run OBDONE again. The test now runs OBVERFY after every stop, so OBDONE's own VERIFY never meets a PENDING file left open by an abend. It should work: OBVERFY repaired that state with the same command and RC 0 (JOB00367). It is still not shown.
- `run_and_report(...) != OK` accepts any failure, including a timeout or a JCL error. After stop 2 the request statuses no longer change, so they cannot reveal a wrong stop.
- The mark set at stop 1 is never cleared until the end. Stops 2-5 therefore show that nothing opens the view too early, not that OBSTAT closes it each time.
- I checked the five jobs by hand and all stopped for the intended reason (see the failure table).
- Suggestion: assert the step and its abend or RC, and repeat OBDONE directly after stop 1.

**M5. The .NET carry-forward deliverable is incomplete.** See the readiness section.

### Low

**L1. OBMENU and OBXFR treat an unreadable control record as "open".** `OBMENU.cbl:53`, `OBXFR.cbl:92`
- OBINQ refuses in that case (`OBINQ.cbl:97`). OBXFR continues, so option 3 can show `POSTED: BALANCES INCLUDE IT` if only the control record is missing.
- No balance is shown beside it, because the inquiry refuses. Suggestion: OBXFR should go to NOT-AVAILABLE unless the response is NORMAL.

**L2. OBSTAT does not handle a missing control record cleanly.** `OBSTAT.cbl:98-102`
- After INVALID KEY it still issues REWRITE. By the verified COBOL rules that gives IKF111I and RC 12, so REFRESH and VIEW should be skipped. Whether OBSTAT goes on to change statuses first is unknown.
- There is no clear message and no documented repair. Running OBDONE again cannot help.

**L3. The view can stay closed in a case OBDONE cannot repair.**
- `REPRO REPLACE` never deletes. If ACCTONL holds an account the master does not have, OBVIEW refuses every time.
- Current programs never add or remove accounts (`BKREST.jcl` comment). It needs BKLOADM with other accounts and no OBINIT. OBINIT would repair it but deletes all requests.
- DEMO and D-031 say the repair is "always the same"; name this exception.

**L4. The operator cannot easily see the state or the date.**
- The CLOSED message names no day, OBLIST prints only the last number for the control record (`OBLIST.cbl:61-63`), and OBSTAT's refusal does not name the last completed day.
- DEMO says `--date DATE` without saying which date. Suggestion: OBLIST shows view state and date; DEMO says "the last completed day".

**L5. Typing `OBXF` directly while closed gives no explanation.** `OBXFR.cbl:105-106` returns without sending a screen when there is no commarea, so the message is lost. By reading.

**L6. Outdated text.**
- `OBEXTR.cbl:11-12` still says "RUN OBSTAT"; the message now says OBDONE.
- `OBSTAT.cbl:8-9` says only status E is changed and a rerun changes nothing. It now also changes the control record and closes the view until OBVIEW has run.
- `docs/online/EXTRACTION.md` rule 2 says "waits for its results"; it should add "or its balances".
- `docs/online/POC.md` does not list V00-V03. The plan file still says "Proposed — not started".

**L7. Screen evidence is overwritten.** Screen numbering restarts with each session in the same folder, so of the five closed inquiry screens at most the last survives, and the first V03 inquiry then overwrites that too. The checks in `results.json` remain.

**L8. The OBDAYCK refusal has no test.** `OBDAYCK.cbl:89-93` was never triggered. No unit test covers the VIEW step or its DD statements.

**L9. Installation order.** OBVIEW, OBSTAT, OBEXTR, OBDAYCK and the three online programs must be installed together. New OBSTAT with old online programs sets a mark that nobody reads. After installation the date line stays blank until OBDONE runs; running it once for the last completed day fills it.

## Failure points and what a teller sees

All jobs of OBDONE need PENDING and ACCTONL exclusively, and a KICKS session holds both shared. So no session can be open while OBDONE runs, and none can span it.

| Point | State left | Teller sees | Basis |
|---|---|---|---|
| Session open when OBDONE is submitted | OBDONE waits | Old balance, `IN BATCH`; consistent | Reading; same mechanism tested in A13 |
| Session started while OBDONE runs | none | `ONLINE BANKING IS CLOSED` | Reading; A13 |
| Day completed, OBDONE never run | Old copy, requests E | Old balance, `IN BATCH`; consistent, but false label (M3) | MVS, V00 |
| OBDONE for a wrong or older day, or while a day is open | Nothing changed, RC 16 | Unchanged | Reading (`OBSTAT.cbl:80-85`) |
| VERIFY RC above 4 | Nothing changed | Unchanged | Reading |
| VERIFY RC 1-4 | New balances, status still E | **Mixed view** (M2) | Reading; not observed |
| Inside OBSTAT before the mark is written | Nothing changed | Unchanged | Reading |
| Inside OBSTAT, S001 (JOB00366) | One A, one E, mark set, PENDING not closed | CLOSED on menu, inquiry, options 2 and 3 | MVS |
| Between status and refresh, S806 (JOB00369) | Statuses done, old copy | CLOSED | MVS |
| During the refresh, RC 12 (JOB00372) | One account copied | CLOSED | MVS |
| Refresh incomplete, RC 0 (JOB00375) | OBVIEW RC 16, `ONLINE ACCOUNTS DIFFER FROM THE MASTER` | CLOSED | MVS |
| Before the view is opened, S806 (JOB00378) | All correct, still marked | CLOSED | MVS |
| OBVIEW abends after its REWRITE | Copy already checked, mark cleared | Correct view | Reading |
| OBDONE repeated twice (JOB00382, JOB00385) | A and R unchanged | New balance, status and day | MVS |
| Repeat of OBDONE fails on a healthy view | Mark set again | CLOSED until repaired; safe | Reading |
| Control record missing | OBSTAT fails | Inquiry refuses; option 3 may still show a status (L1) | Reading |
| Reset (OBINIT) | New control record, blank date | Start balances, no date line | Reading |
| Older installation, blank date | Not marked | Open, no date line | Reading |

## Other attacks tried

| Attack | Result |
|---|---|
| ISSUE-ID loses the mark or date | No. It reads the whole record for update, adds 1 and rewrites it (`OBXFR.cbl:120-129`). A new request is written under its own key |
| Result screen after submit, Enter or PF2 | CHECK-VIEW runs first on every OBXFR call |
| Menu option 3 | Goes through OBXFR; closed at all five stops |
| Retry reposts or reopens a day | No. OBDONE writes only PENDING and ACCTONL; OBSTAT changes only E of that day. `day --restart` on a completed day is refused by BKREST (`BKORULE.cbl`, CHECK-IN-PROGRESS) |
| Next day opened while closed | OBEXTR refuses (MVS); OBDAYCK also refuses (reading) |
| New refusal blocks a legitimate case | None found. OBDONE for the marked day stays possible, because no later day can open meanwhile |
| Requests returned to P (OBSTAT RC 4) | Refresh and view still run; the balance does not contain them. Consistent |
| OBVIEW at end of file | Correct. Both files are read together and the loop ends at the first difference or when both are at end. No read after end of file |
| OBVIEW with different record counts | The shorter file becomes HIGH-VALUES, so they differ and it refuses. By reading; the MVS case had equal counts and different content |
| COBOL-68 rules | Followed: no scope terminators, control record read just before REWRITE, keys not at byte 0, no line beyond column 72 |

**S03B after an abend.** In the first run OBLIST abended S03B with `IEC161I 056-084` because OBSTAT's abend left PENDING open. KICKS could still read the file and showed CLOSED before any VERIFY (second run). OBVERFY and the new DEMO row are a reasonable answer.

## Verification details
- **Figures by hand:** 1500.00 - 10.00 = 1490.00; 25000.00 + 10.00 = 25010.00; 50.00 - 9000.00 is below -1000.00, so P03; total 27550.00. The dump after the repeats (JOB00387) shows the same. Interest accrual of 1002: 25010 x 0.025 / 365 = 1.713014, as printed.
- **Good path:** OBDONE JOB09835 has all four steps RC 0, `OBSTAT 20261202 POSTED 0000002`, 4 records copied, `ONLINE VIEW OPEN`.
- **Compile:** RC 4 with only IKF4072I-W in the build log of copy a, a known harmless warning.
- **Can the suite fail?** Yes, it did twice. There is no run of these tests against the old programs, so the original defect was not demonstrated by them.
- **Offline:** 143 unit tests OK; `analyse.py --check` up to date.

## Acceptance criteria

| Criterion | Status |
|---|---|
| No inconsistent view shown as current after any injected refresh failure | Met for the five injected failures (MVS). Exception by reading: M2. Label: M3 |
| Recovery without reposting | Met (MVS) |
| Both users resume with current balances and correct status | Met (MVS, V03 for HERC02 and HERC01) |
| Scope 1: durable state; pending, extracted, posted/rejected and unavailable distinguished | Met. "Stale" is not clearly shown (M3) |
| Scope 2: steps safe to retry, expected generation verified | Met, except M2 |
| Scope 3: failures inside OBSTAT, between, during, before release | Met, with the limits in M4 |
| Scope 4: navigation works, message is clear | Met for tellers; operator information is thin (L4) |
| Common suite | **Open:** refresh is red, guards, banktest and regress not seen with this build |
| Demonstration | Shown on staging copy a; not on the normal MVS |

## .NET-readiness verdict

**Not yet passed; one specific blocker (M5).**
- **Batch contract:** unchanged. No core batch program, TRANREC layout or report changed, so the C# version and the other five need no change.
- **Changed for online:** the control record now carries the view state and date (`PENDREC.cpy`), described in D-031. Expected results are derived by hand in `tests/online/EXPECTED.md`.
- **Blocker:** plan 08 must hand over the *posted/rejected lifecycle and the freshness/coherence guarantees*. They are spread over D-030, D-031, a copybook comment and COBOL. The interruption cases exist only as Python code, not as machine-readable data. Plan 07 delivered both forms (`EXTRACTION.md`, `extract.json`).
- **To close it:** one short contract with status meanings, allowed transitions, what may be shown in each state and the "balances as of day" rule, plus one data file with requests, stop points and expected visible result.
- **Intentional difference to record:** a modern version should commit results and balances in one transaction. It must keep the guarantee and the visible day, not the closed state or the repeat procedure.

## Not verified
- `guards`, `banktest` and `regress` with this build. I did not re-run `regress.py`, because MVS jobs were excluded.
- Whether IDCAMS VERIFY can end RC 1-4 here (M2).
- A missing or damaged control record, OBDONE repeated directly after an abend, an abend inside OBVIEW, a cancelled job, an MVS crash.
- The OBDAYCK refusal, OBVIEW with different record counts, and more than four accounts.
- Installation and demonstration on the normal MVS.
