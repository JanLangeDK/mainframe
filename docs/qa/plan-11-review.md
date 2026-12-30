# QA review: plan 11, bounded inquiry and request history

Reports of the independent reviewer, unchanged except for paths of temporary folders.

## Round 1

# QA of plan 11 (diff 743406b..8251a07)

## Verdict: PASS WITH FINDINGS. Not acceptable yet.
- **Code:** I found no way that OBARCH itself loses, duplicates or double-posts a request, except possibly in a Hercules crash (M1).
- **H1 blocks acceptance.** It is a RUNBOOK step that, followed literally after archiving, makes a teller enter a posted transfer again.
- **HEAD has no MVS evidence.** `scripts/acceptance.py` does not include `volume.py` or `recovery.py`, so "the full acceptance suite" will not exercise this plan. Both must be started separately (see "Not verified").
- **.NET-readiness gate: NOT PASSED YET** (end of report).

Paths are relative to (test tree) p11. "Reading" means not reproduced on MVS.

## Findings

### HIGH
**H1. The crash procedure can cause a double posting once an archive exists (reading).** `docs/RUNBOOK.md:58` (step 3) and step 5.
- Step 5 tells each teller to compare the numbers written down with the list from step 3. A number "not there at all was lost too: enter that transfer as a new one".
- That list is OBLIST, which reads PENDING only. Archived requests are missing from it.
- Scenario:
  1. ON…1 is posted on 20261202.
  2. Day 20261203 completes and OBARCH moves ON…1 to PENDARC.
  3. Hercules crashes. The teller's sheet has ON…1, OBLIST does not.
  4. The teller enters it again under a new number, and it is posted twice.
- The sentence limits itself to "the last minute", but the comparison it prescribes does not.
- The tests miss this because `recovery.py finish()` uses menu option 3, which does look in the archive. The written procedure does not.
- Option 3, or OBLIST plus OBARCL, would give the right answer.

### MEDIUM
**M1. "Stopped anywhere … never in neither" (D-034, `docs/DECISIONS.md:169`) is not supported for a Hercules crash (reading).**
- It holds for failed steps. The three stop tests show it (jobs 1890, 1891, 1892).
- All five steps of job 1892 ran in about 1 second (16.39.21 to 16.39.22). That is inside the 10-second disk-write window of D-032.
- If a crash keeps the catalog change (PENDING replaced) but not all PENDARC tracks, finished requests are in neither file. Option 3 then says `NEVER ISSUED`, which invites re-entry.
- I have not shown that Hercules can write in that order. Nobody has tested that it cannot.
- Nothing would detect the loss. The RUNBOOK rule "control record is there, so all requests are" proves PENDNEW complete, not PENDARC.
- The crash section never mentions OBARCH. Step 3 says "PENDING not found: the crash hit OBPENDX".

**M2. The tests would pass if OBARCH archived live transfers.** `tests/online/volume.py`, `volume()` and `archive()`.
- When OBARCH runs, PENDING holds only finished requests, one old unused number and the control record. There is no status P, no status E and no recently issued number.
- A P record has a blank business date, and blank sorts below any date. A version that forgot the status test would move P records to the archive, where they are never posted. All 39 checks would still pass. This is the most dangerous possible defect in this program.
- The same goes for a version that expires every unused number regardless of date.
- `t.requests()` also filters out status I (`scripts/onlinetest.py:144`), so a wrongly kept or lost number does not show there.
- The actual code is right (`banking/online/cobol/OBARCH.cbl`, SPLIT-ONE).

**M3. The interrupted-archive checks assert only "the job failed".** `volume.py`, `archive_job(..., False)`.
- Any failure passes, including a JCL error. The logs show the intended steps did fail this time.
- Neither file's contents are checked after each stop. "In both, never in neither" is inferred from the final count of 60,003.
- No online lookup is made while a request is in both files.

**M4. PENDARC full has no remedy (reading).** `banking/online/jcl/OBARCIN.jcl`, `docs/RUNBOOK.md:84-86`.
- It fails safely: ARCHIVE gets a non-zero RC, COPY and SWITCH are skipped, PENDING is untouched.
- The RUNBOOK then says "Failed: run it again", which fails every time. OBPENDX enlarges only PENDING, and there is no equivalent for the archive.
- PENDING then grows past 20,000 and the inquiry shows no totals for good.
- D-034 says "only grows" but names no capacity. From general VSAM knowledge, UNIQUE clusters are limited to about 16 extents per volume. With 20000/10000 that is about 170,000 records, or less if TSO001 fills first. I did not verify that figure here.

**M5. PENDARC is missing from the recovery jobs (reading).** `banking/online/jcl/OBVERFY.jcl` and `OBRECTL.jcl`.
- Both verify only the older files. OBARCH verifies PENDARC itself.
- If PENDARC was left open by a crash during the ARCHIVE step, OBRECTL and OBARCL should abend S03B, as D-032 found for PENDING.
- DEMO.md tells the operator to run OBVERFY for S03B. That would not help here.

**M6. The refused inquiry shows a balance without its business day. Confirmed by evidence.** `banking/online/cobol/OBINQ.cbl`, SHOW-PENDING.
- Screen `results/staging-a/online/20261230-163640/012-HERC02-volume-0000001001.txt` shows `POSTED BALANCE 1,470.00 AFTER THE BUSINESS DAY NAMED BELOW`. The line below reads only `TOO MANY REQUESTS, NO TOTALS. ASK THE OPERATOR.`
- This breaks guarantee 2 in `docs/online/STATUS.md` ("Every balance is shown with the business day it belongs to").
- The older "not available" branch has the same gap.

**M7. The new OBRECT archive logic has never been run.** `banking/online/cobol/OBRECT.cbl`, READ-ARCHIVE.
- There is only a compile. `recovery.py control` uses an empty archive, so it would pass even if OBRECT ignored PENDARC.
- The case that matters is a lost control record with the highest number only in the archive. Numbering would then restart too low, and a later archive run (REPRO REPLACE) would overwrite the old request.
- By reading, the code is correct.

### LOW
- **L1. Unused numbers expire sooner than the text suggests (reading).** A number carries the day of the view, which is the previous business day. A number issued before batch day D therefore expires in the OBARCH run right after D.
  - With the crash procedure: a transfer shown as RECORDED but lost in the crash stays at status I. If step 4 completes the day and OBARCH runs before the teller returns, option 3 says `THIS NUMBER WAS NEVER USED AND HAS EXPIRED`, and step 5's instruction to finish it with option 3 is impossible.
  - No money is posted wrongly, but the teller is not told to enter it as new. The RUNBOOK should forbid OBARCH until step 5 is done.
- **L2. `run OBINIT` alone resets numbering to 1 but keeps PENDARC (reading).** New requests reuse archived numbers, and the next OBARCH silently overwrites the old records. `obank.py reset` is not affected.
- **L3. The limit is really 19,999 requests (reading).** The control record is read and counted too, so exactly 20,000 requests are refused. The test uses 19,900 and does not see the boundary.
- **L4. OBARCH silently resets the size of PENDING to 4000 2000 (reading),** even after a larger OBPENDX. The RUNBOOK does not say so.
- **L5. Archived requests disappear from "LATEST REQUESTS".** A teller who did not write the number down cannot find them, and no screen or DEMO text says so.
- **L6. OBARCL should print the archive's seed record as `LAST NUMBER ISSUED: 0000000000 … : OPEN` (reading),** which is misleading in an archive list.
- **L7. Document errors:**
  - `docs/online/POC.md:71` says 30,000 was measured "before the limit was set". The limit was 32,000 at that time.
  - The STATUS.md life-cycle table still says I goes to "P, or stays".
  - POC.md still says "No authorisation". This is older than plan 11.
- **L8. Untested refusals and cases:** OBARCH with OBDONE missing, OBARCH without a control record, an archived rejected request, a supervisor viewing an archived request, and OBARCIN run twice.

## Checked without finding a defect
- **OBARCH selection:** only A, R or I with an earlier date moves. P, E and the control record always stay. An empty SYSCTL is refused.
- **Order and conditions:** the archive is written before PENDING is touched. Every later step needs RC 0 from all earlier ones.
- **Online submission** writes only to PENDING, so an archived number cannot be recorded again.
- **Stale archive copy of a number:** if a number is in both files and is then used, PENDING is read first, and the next OBARCH replaces the old copy.
- **OBPENDX and OBPENDR:** each run deletes an old PENDNEW first. OBPENDR is refused while PENDING exists.
- **OBEXTR, OBDAYCK, OBSTAT, OBDONE and day restart** depend only on E records and the control record, which OBARCH never moves. OBARCH between BKCOMIT and OBDONE is refused.
- **OBARCH against BKBKUP:** BKBKUP's `DISP=OLD` on SYSCTL keeps them apart.
- **Ownership:** the owner check comes before the expiry message. The supervisor's request was refused to the teller from the archive.
- **Totals:** past the limit no totals or lines are shown, never partial ones.
- **Upgrade without PENDARC (reading):** the CLIST refuses to start. With only the program installed, a failed archive read gives NOT AVAILABLE, not NEVER ISSUED.
- **Hand calculation:** 1001: 1500 - 10 - 20 - 30 - 40 = 1400.00. 1002: 25000 + 100 = 25100.00. Archive: 60,000 + 3 = 60,003. All match EXPECTED.md and the run.

## Evidence
| Item | Result |
|---|---|
| Builds on a and b | max RC 4. The COBOL warnings listed are all IKF4072I (known benign) |
| volume.py on a, limit 32,000 | 39/39. Inquiry: 3,000 in 0.56 s; 12,000 in 1.12 s; 30,000 in 2.24 s; 60,000 refused in 2.38 s; after archive 0.34 s |
| access and refresh on b | 92/92 |
| OBARCH, job 1882 | SPLIT RC 16, `A DAY IS IN PROGRESS`, later steps not executed (intended) |
| OBARCH, jobs 1890, 1891, 1892 | RC 12, 12 and 8 at the intended step. `ARCHIVED 0060003 KEPT 0000002` each time |
| OBARCH, job 1894 | RC 0, `ARCHIVED 0000000 KEPT 0000002` |
| Unit tests, run by me | 148 OK. A search of `tests/unit` for OBARCH and OBRECT was blocked by the QA guard, so offline coverage of them is unknown |
| `analyse.py --check`, run by me | up to date |

## .NET-readiness gate: NOT PASSED YET
- **In order:** the batch contract is unchanged. The diff touches no core batch program and nothing under `modernization/`. Expected results are written by hand.
- **Blocker 1:** the plan 11 deliverable is a "bounded query/paging contract, request-retention and freshness policy". `docs/online/STATUS.md` has only two sentences on the archive. It lacks the read limit, the refused-inquiry state, the exact retention and expiry rule, and what is a business rule versus a mainframe limitation.
- **Blocker 2:** there is no machine-readable fixture. The scenario exists only inside `volume.py`. Plans 07, 08 and 10 each have a JSON file.
- **To record:** the C# and the five other batch versions at this commit. I did not run them.

## Not verified
- Anything on MVS at HEAD: the 20,000 limit, 19,900 with totals, 30,000 refused.
- `recovery.py`, especially `full` and `control`, with the new OBRECT and OBRECTL. I saw no run of either.
- A crash during OBARCH, a full PENDARC, or OBARCIN on a system that already has data.
- Two users running long inquiries at once. Files are shared one user at a time, so waiting could add to the 5-second limit.
- `regress.py`, `banktest.py` (MVS and `--impl`), and the c3270 demonstration.

## Needed before acceptance
1. Fix H1.
2. Add P, E and fresh I records to the archive test (M2).
3. Run OBRECTL with a filled archive (M7).
4. Close the two gate blockers.
5. Run `volume.py`, `recovery.py full control` and the acceptance suite at the final commit.
6. Fix M1, M4, M5 and M6, or accept them explicitly in D-034 and the RUNBOOK.

## Round 2

# QA round 2 of plan 11 (p11f, commit df19af1 against main)

## Verdict: PASS WITH FINDINGS
- **Round 1:** H1 and M2 to M7 are closed. M1 is closed for the run that drops, not for the run that copies (N1). No HIGH finding is open.
- **Merge in OBARCH.cbl:** I found no defect, by reading and in the MVS results.
- **Acceptance still needs:** a decision on N1, and the running tests to finish green. At my last look `r11h-c.log` had passed only the first day of `crash_archive`, no crash had happened yet, and `acc11.log` did not exist.

"Reading" means not reproduced. Paths are relative to (test tree) p11f.

## New findings

### MEDIUM
**N1. Every archive run still replaces the whole PENDING file inside the crash window, including the run that only copies (reading).** `banking/online/jcl/OBARCH.jcl`, steps COPY and SWITCH.
- The first run writes the archive, writes a new file with every record of PENDING, deletes the old PENDING and renames. Round 1 timing: all steps in about 1 second. Nothing was dropped, so this replacement is not needed.
- Scenario: Hercules dies within about 10 seconds after either run. The catalog change is on disk, but tracks of the new PENDING are not.
  - The old PENDING is already deleted, so waiting P requests are lost too, not only old ones.
  - After the first run the archive copy may be missing as well, so an old request can be in neither file.
- The 15-second pause protects only the old records against a crash after the second run.
- I have not shown that Hercules writes in that order. OBPENDX has had the same exposure since plan 09, but it is rare. This is routine and happens twice per archiving.
- Detection is the existing rule "is the control record in OBLIST?", and the remedy is the last cold backup. That rule assumes the last record copied is also the last one written to disk, which is not shown either.
- These statements are therefore too strong:
  - `docs/online/STATUS.md`: "always in at least one of the two places, also after a crash"
  - `OBARCH.cbl` header: "no crash between the two writes can lose it"
  - `archive.json`, rule 1
- Options: skip COPY and SWITCH when nothing is dropped, and leave time between writing PENDNEW and deleting PENDING. Or accept the risk explicitly in D-034.
- `crash_archive` holds two requests, so it can show total loss but hardly a partly written file. A green run supports the claim but does not prove it.

**N2. No test covers a number that is in the archive and is then used.** `tests/online/volume.py`.
- Real sequence: the first run copies an unused number, a teller uses it during the 15 seconds (or days later if the second run never came), and it is posted.
- The program handles it correctly by reading. The records differ, so the next run replaces the archive copy, and only a later run drops the PENDING record.
- A version that compared only the number would drop the posted request and leave `NEVER USED AND HAS EXPIRED` in the archive. The teller would enter it again, and it would be posted twice.
- All 71 checks would still pass, because the only number the test uses was never copied to the archive.

### LOW
- **N3. OBARCX has the same crash window (reading).** By then the archive is the only place for dropped requests. The RUNBOOK gives OBARCR but no completeness check, such as whether the last line of OBARCL is present.
- **N4. RUNBOOK crash step 3 covers only a missing PENDING (reading).** After a crash in OBARCX, PENDARC is missing and OBVERFY does not start. OBARCR is mentioned only in the archive section.
- **N5. The 15 seconds hold when Hercules alone dies.** D-032 says more can be missing after a power failure of the Mac. D-034 and STATUS.md do not repeat this limit.
- **N6. Full archive never produced.** OBARCX was tested on an archive that still had room. The RUNBOOK does not say that TSO001 must hold the old and new archive together, as it does for OBPENDX.

## Round 1 findings
| Finding | Status | Basis |
|---|---|---|
| H1 crash step 5 | Closed | Missing from the list: ask with option 3. Only `NEVER ISSUED` means enter again |
| M1 crash during archiving | Partly closed | See N1 |
| M2 live requests in the archive test | Closed | P, E, fresh and old unused numbers, last-day and earlier A, and R are present. Expected retention comes from `archive.json` |
| M3 state after each stop | Closed | Both files are compared after each stop (number, status, day) |
| M4 archive full | Closed, see N6 | OBARCX and OBARCR ran, including a stop between delete and rename |
| M5 VERIFY of PENDARC | Closed | OBRECTL job 1218 RC 0. OBVERFY read only |
| M6 balance without its day | Closed | Screens show `… BALANCE AFTER 20261202`. The "not available" branch blanks the balance (reading) |
| M7 OBRECT with the archive | Closed | Highest number only in the archive; next number was 5000060001 |
| L1, L2, L4 to L7 | Closed in documents | RUNBOOK, POC, STATUS, D-034, OBARCL comment |
| L3 limit is 19,999 requests | Closed in document | D-034 says the control record counts. The boundary itself is not tested |
| L8 refusals and cases | Closed | All five cases are now tested |

## Checked without finding a defect
- **Merge:** both files are read in key order. The archive's seed record sorts last, and end of file becomes HIGH-VALUES, so nothing is read past the end. All 120 bytes are compared before a drop.
- **Partly lost archive copy:** each record is checked by itself, so only records really there are dropped and the others are copied again.
- **Records in both files:** the screens read PENDING first, so a number still there can be used, and totals never depend on the archive.
- **P, E and the control record** never reach the drop path. OBEXTR, OBDAYCK, OBSTAT and day restart are unaffected.
- **Second run after a failed first one:** `obank.py archive` stops at the first error.
- **Hand calculation:**
  - 1001: 1500 - 10 - 20 - 30 - 40 - 50 = 1350.00
  - 1002: 25000 + 150 = 25150.00
  - Archive: 60,000 + 4 = 60,004, then 60,005

## Evidence
| Item | Result |
|---|---|
| volume.py on c (`o11g-c.log`) | 71/71. 19,900 in 1.60 s; 30,000 and 60,000 refused in 1.62 s and 1.63 s; after archive 0.35 s |
| OBARCH counts in the job outputs | `COPIED 0060004 DROPPED 0000000 KEPT 0060008`, then `COPIED 0000000 DROPPED 0060004 KEPT 0000004` |
| Build on c (`b11g-c.log`) | no step above RC 4, no C, E or D diagnostics |
| Unit tests, run by me | 148, OK |
| `analyse.py --check`, run by me | up to date |

## .NET-readiness gate: PASS on content, conditional on the running suite
- **Contract:** STATUS.md now defines what is current, search by number, expiry, the read limit and no partial totals. It separates business rules from platform limits.
- **Fixture:** `tests/online/archive.json` is machine-readable, written from the contract and used by the test.
- **Batch contract:** unchanged. The diff is empty for core batch COBOL, JCL, copybooks, `modernization/`, `tests/banking` and `tests/golden`.
- **Conditions:**
  1. `acc11.log` shows C# and the five other versions passing at this commit.
  2. The crash sentence in STATUS.md and `archive.json` is corrected or made true (N1). For a modern version the safe result stays the requirement.

## Not verified
- `crash_archive`, `full`, `control`, the acceptance suite and the builds on a and b: not finished, or not read by me.
- That the programs in `o11g-c.log` equal this commit. The run was before the rebase, and I rely on your statement.
- A genuinely full archive, a power failure, two users running long inquiries at once, OBARCIN on an existing system with data, and the c3270 demonstration.

## Round 3

# QA round 3 of plan 11 (p11f, commit 6c6988c)

## Verdict: FAIL at this commit
The single-run design is right, and I found no defect in the archive job itself. Two things block acceptance:
- **The new crash test fails** (`r11i-c.log`, `crash_archive`), so no crash evidence exists for this design.
- **The failure exposes a false success in the job tooling:** a job cut off by the crash is reported as OK.

Both look small to fix. Paths are relative to (test tree) p11f unless stated. "Reading" means not reproduced.

## Open findings

### HIGH
**R1. A job cut off by a crash is reported as "OK". Confirmed by evidence.** `scripts/mflib/parse.py:44` (`ok`), `scripts/mflib/jobs.py:173` (`exit_code`).
- Hercules was killed during the pause of OBARCH job 1468. After the restart JES2 printed what it had: VERIFY, SPLIT, ARCHIVE and COPY with RC 0. WAIT and SWITCH never ran.
- The tool reported `JOB OBARCH (JES2 job 1468) -> OK max RC=0`. The saved JSON has `"ok": true` and the in-flight record was cleared.
- The output contains no `ENDED` line, neither IEF404I nor `$HASP395`. The parser judges only the steps it sees and does not notice that the job never ended.
- This breaks the project rule that success needs MVS evidence.
- The parser is older than this plan and used by every job. The new pause makes the case likely, because the job now spends about 15 of its 16 seconds between COPY and SWITCH.
- Consequences (reading):
  - OBARCH: the operator believes the archive is done. No data is harmed.
  - `inflight.py resolve` uses the same check and would also say OK.
  - A day whose BKCOMIT is cut after its CHECK step would be recorded as `chain …: OK` although the day is still open. The guards on MVS should stop later jobs, so I see no double posting, but the evidence record would be wrong.

**R2. `crash_archive` fails, so the crash behaviour of the new job is unproven.** `tests/online/recovery.py`, `crash_archive`.
- `settle(inflight.load())` gets None, because R1 had already cleared the record, and ends with a TypeError.
- The checks on the two files after the crash never ran. The second crash, right after the job, never happened.
- The green `crash_archive` in `r11h-c.log` belongs to the withdrawn two-run design, without the pause.
- Making the test accept None without fixing R1 would hide R1.

### MEDIUM
**R3. Documents claim crash safety that is not yet shown.**
- `docs/online/STATUS.md`: "this holds for a failed step and for a crash of Hercules". The failed step is shown, the crash is not.
- `tests/online/EXPECTED.md` describes both crashes as expected results, which is fine, but they have not been observed.
- This closes when `crash_archive` passes. Even then it is two crashes with two requests, so "designed for, tested twice" is what the evidence would support.

### LOW
- **R4. Leftover from the two-run design:** D-034 still says "the archive job reads all of it" about PENDARC. Only the merge did. OBARCH now writes by key, and only OBARCX reads the whole archive.
- **R5. No test checks the pause.** If OBWAIT returned at once, all 76 checks of `volume.py` would pass. I confirmed the pause from the job logs instead.
- **R6. "Stopped during the pause" in `volume.py` is really "WAIT step abends S806".** The state of the files is the same, but only the crash test exercises a stop inside the pause.

## Is the single-run job right? Yes
- **Order:** archive, new PENDING, pause, delete and rename. Both new files are closed before the pause starts, and nothing is deleted before it ends.
- **COND:** `COND=(0,NE)` on every later step. A failed COPY or WAIT flushes SWITCH, shown in jobs 1392 and 1395.
- **PENDING stays locked during the pause,** because SWITCH still refers to it with `DISP=OLD`. No session can start in between.

| Stopped at | State | Rerun |
|---|---|---|
| VERIFY, SPLIT | nothing changed | run again |
| ARCHIVE | PENDING unchanged, archive may have some copies | run again, REPLACE overwrites them |
| COPY, WAIT | PENDING unchanged, old requests in both files | run again, PENDNEW is made anew |
| between delete and rename | PENDNEW complete | OBPENDR |

- **OBWAIT.asm:** the save area is chained both ways, the caller's registers are restored and register 15 is set to 0. `BINTVL=TIME` points to a fullword 1500, which is 15.00 seconds. It assembled with no statements flagged, and the link step had RC 0. It is not reentrant, which is fine for a batch step.
- **Measured pause:** COPY to WAIT took 15 seconds in jobs 1399 (17.27.05 to 17.27.20), 1403, 1408, 1421 and 1436.
- **OBPENDX and OBARCX:** WAIT ran with RC 0 before SWITCH in jobs 1370, 1439, 1424 and 1426.
- **If OBWAIT is missing from the load library,** the step abends and nothing is deleted.

## Round 2 findings
| Finding | Status |
|---|---|
| N1 PENDING replaced inside the crash window | Closed in the design; proof open (R2) |
| N2 number in the archive, then used | Closed. Used for 60.00 while in both files, posted once, archived as `A 20261204` |
| N3 OBARCX | Closed: pause, plus a completeness check in the RUNBOOK |
| N4 PENDARC missing after a crash | Closed: RUNBOOK step 3 |
| N5 power failure | Closed: D-034 and STATUS.md say it is not covered |
| N6 room on TSO001 | Closed in the RUNBOOK. A genuinely full archive is still untested |

**Leftovers of the two-run design:** `obank.py archive`, the merge, its counters and the PENDARC DD in SPLIT are gone. Only R4 remains.

## Evidence
| Item | Result |
|---|---|
| `o11i-c.log` (volume) | 76/76. The largest inquiry time was 1.62 s, 0.35 s after the archive |
| p11g against p11f | sources identical; only build output and virtual-environment files differ |
| `acc11.log`, previous commit df19af1 | 34/34, including all six modern versions |
| `r11i-c.log` | `crash_archive` FAIL, `full` running, `control` not started when I looked |
| `acc11k.log` | exists, still empty |
| Unit tests and `analyse.py --check`, run by me | 148 OK; up to date |

Hand calculation:
- 1001: 1500 - 210 = 1290.00
- 1002: 25000 + 210 = 25210.00
- Archive: 60,005 copied at first, plus the 30.00, the 40.00 and the 50.00 = 60,008. The 60.00 replaces its own unused copy.

## .NET-readiness gate: PASS on content, still conditional
- **In order:** the contract in STATUS.md is complete, and it says a modern version must guarantee "in at least one place" without exception. `archive.json` has the new rule for a number used late.
- **Batch contract:** unchanged. All six modern versions passed at df19af1, and round 3 changes nothing under `modernization/` or in the core batch.
- **Conditions:** `acc11k.log` passes at the final commit, and R2 is green so that the crash sentence is true.

## Needed before acceptance
1. Fix R1: a job without its end message must not count as OK. Add a unit test that uses the output of job 1468.
2. Correct `crash_archive`, then run it green, with `full` and `control`.
3. Run the acceptance suite at the final commit. The parser serves every job, so a change there needs the whole suite.
4. Correct R4.

## Not verified
- Any crash with the new job, beyond the output of job 1468. I did not see the state of its files.
- `full` and `control` with the pause in OBPENDX.
- The acceptance suite at 6c6988c. The build on copy a shows only OK jobs; I read the one on b only in part.
- That 15 seconds is always enough. It rests on the D-032 measurement (8.3 s survived) and the 10-second setting.
- A power failure, a genuinely full archive, OBARCIN on an existing system with data, and the c3270 demonstration.

## Round 4

**Verdict: PASS WITH FINDINGS** at 974a407, conditional on two unfinished runs. I changed nothing and submitted no jobs.

Paths are under `(test tree) `.

**Still open**
- `acc11m.log`: 21 PASS, 0 FAIL so far (34 suites expected).
- `o11m-c.log` (volume.py): no FAIL so far; the new pause check has not run yet.

**Findings**

| ID | Status | Evidence |
|---|---|---|
| R1 | Closed | `p11h/scripts/mflib/parse.py`: `completed()` needs `$HASP395 … ENDED`. Fixture is real job 1468. In `r11m-c.log`, cut-off job 1823 reports `NOT OK` with `CUT OFF`. Unit tests: 149 OK, run by me. |
| R2 | Closed | `r11m-c.log`: 52/52 pass (crash_archive, full, control). |
| R3 | Closed for the two crashes tested | Crash during the pause and crash right after the job: no request missing; the second archive run put each in its place, balances PASS. |
| R4 | Closed | D-034 wording corrected. |
| R5 | Implemented, not yet proven | `volume.py` checks `pause(output) >= 14`. I measured 15 s by hand in earlier job logs. |
| R6 | Not closed, LOW | The diff does not touch the `"during the pause"` label in `volume.py`. That case replaces `PGM=OBWAIT` with `NOSUCH`, so the pause never starts. |

**"Ended" rule**
- **Good job turned into a failure:** none found. Of the saved outputs I searched in `p11h/results/jobs` and the staging results, nine lack `$HASP395`. Two are the real cut-offs (1468, 1823). The other seven have no step RCs and were already `ok: false`; the five I opened were JCL errors or terminated before any step.
- **Bad job hidden:** none seen, but possible; see N1.

**New finding**
- **N1, LOW (from reading, not reproduced):** `ENDED` matches anywhere in the output, for any job name. A cut-off job whose SYSOUT contains another job's `$HASP395 X ENDED` would count as ended. Tie the match to the JES2 log line and the job's own name and number.

**.NET-readiness gate: PASS on content, conditional on `acc11m.log`.** All six modern versions pass there and in the full 34/34 run at 6c6988c. Nothing under `modernization/` or in the core batch changed since.

**To accept:** both logs must end green, including "it paused before the old file was deleted". R6 and N1 do not block.
