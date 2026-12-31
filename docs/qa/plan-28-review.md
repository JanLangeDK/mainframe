# Plan 28: independent review

Reports of the independent reviewer. Left out are paths, the name of the user and the notes that were not meant for publication. The points of the re-check were fixed afterwards (959b268, 16ff975) and not reviewed again.

## First review

# Independent review of plan 28: contract, expected results and separated roles

Commit `0073552` on branch `plan-28`, compared with `dd120d9`. The review was read-only, and I did not open the private cases.

## Verdict: FAIL, not ready to accept yet

The structure is sound, and every expected value I recalculated is right. Three things block acceptance:
- Two open points in `OPEN.md` are material. The owner was not asked about them, and the gate can not see them.
- One owner-approved change (RS-19) has a case that the old behaviour would also pass.
- The only saved run of the role boxes shows three failures.

All three can be fixed without a redesign.

## What I ran
- `uv run scripts/qarun.py 0073552 offline`: **PASS**, all six checks. This includes the unit tests for the public cases, the reference model and the seven wrong readings. Evidence: `results/qa/0073552-20270101-000858-offline/report.json`.
- I compared the contract with the cited source and recalculated cases by hand.
- My permissions do not allow `roles.py` or `daycases.py`, so I judged those from code, unit tests and saved output.

## 1. Does the contract follow from its sources?
Mostly yes. I compared the "observed" obligations with the cited JCL and COBOL and found no false statement. The five answers are carried over correctly into RS-05, RS-08, RS-10, RS-16 and RS-20. RS-19 and RS-23 also differ from the old system. The draft showed them to the owner under "Do not copy from the old system".

The gap is in what was left out:
- **When a confirmation counts.** In the old system the balance check and the exception report count only after interest is finished (`banking/cobol/BKORULE.cbl:115-119`), and starting interest withdraws earlier ones (`banking/cobol/BKCTL.cbl:86-89`). The contract does not say this.
- **Adding interest twice.** The old system accepts interest only when posting is finished and interest has not been started (`BKORULE.cbl:124`, `131-134`). RS-05 says only "once posting is recorded as finished", which can be read as "any time after".
- **Opening a day.** The need for a validation of the same date, and the rule that no month end is skipped, appear only in a note to RS-14.

## 2. Expected results
I recalculated these 20 cases from `CONTRACT.md` and `CASES.md`: EX-01, 02, 07a, 08, 09b, 09c, 10b, 12, 15, 16, 18x, 19, 20, 21c, 22, 23, 23b, 25x, 26 and 27a. **All amounts, histories and progress values are right.**

Every obligation is named in a case, but these are only partly tested:

| Rule | Not tested |
|---|---|
| RS-19 | The new "together or not at all" part (finding 2) |
| RS-17 | Closing with another date, or with no day in progress |
| RS-05 | Interest before posting, and interest a second time |
| RS-09 | The content of a customer: the case form holds only names |
| RS-21 | Real overlap: a driver may run the two postings one after the other |

`OPEN.md` lists other things the cases can not show, but not the last two rows.

## 3. Is a shared misreading caught?
The demonstration is real but narrow. The reference model was committed before the expected results and did not change afterwards. Five of the seven wrong readings are old behaviours; the other two concern posting. None concerns interest, confirmations, dates or month ends.

By reading, all public cases would miss a build that:
- adds interest again after it finished or stopped partway;
- lets a balance check made before interest count for closing;
- closes the day in progress when another date is given;
- treats only day 31 as a month end;
- asks for confirmation again after a failed restore of a finished day.

## 4. Role separation
- The builder and the author get only the contract and the case form, without source or answers. The "old" texts and notes describe old behaviour but no expected results.
- The changed probe proves at least as much as before: it now compares the whole file, not one word.
- The gate works for listed decisions only (finding 1).

## 5. Is OPEN.md honest?
Not fully. It says none of the points is for the owner and that "no case judges the choice". The first is wrong for two points. The second is wrong for confirmations: EX-02, EX-10b, EX-21c and EX-27a require a balance check to be accepted **before** interest. A build that follows the old rule would fail them.

## 6. Public repository
I found no hint at the content of the private cases, the private variation or the planted faults. The published discovery rules agree with the public source.

## 7. Acceptance criteria

| Criterion | Result |
|---|---|
| 1. Role inputs verified; private results unreadable for the builder; blocked access tested | **Not shown.** The folder contents are tested, but there is no passing box run (finding 3). |
| 2. Every obligation has an expected result; material questions block building | **Not met** (findings 1, 2 and 4) |
| 3. A shared misreading is caught; divergences and approvals recorded | **Partly met.** Shown for seven readings; RS-19 is not really shown. |

## Findings by severity

**High**
1. **Two material questions are treated as free choices** (`evaluation/blind/roles/restart/OPEN.md:3`, `:7`, `:8`).
   - *Confirmations:* a build may accept a balance check before interest and keep it. The day can then be closed on a check made before the balances changed. The reference model allows this (`scripts/mflib/dayreference.py:112-124`).
   - *Interest:* repeating it after a partial run can pay some accounts twice. A second run after it finished is not listed at all.
   - The gate reads only `decisions` in `contract.json` (`scripts/mflib/roles.py:30-33`), so nothing blocks the builder. Ask the owner, or adopt the old rules and record that. Then correct the four cases if needed.

2. **The case for RS-19 does not test what was decided.**
   - The old risk is a failure *after* the closing is recorded but before the history is safe. The only fault offered is `"before record"` (`CASES.md:22`), where the old system already behaves correctly. A build with the old gap would pass EX-19 and EX-20.
   - `ClosesFirst` is caught only because it applies that fault after the record (`dayreference.py:203-210`), contrary to the fault's definition.
   - The approved contract also dropped the note that explained the gap.

3. **There is no passing evidence for the role boxes.** `results/plan28/probe-implementation-draft.txt` shows 105 of 108 with three rows OPEN, from before the probe was changed. Save a run for every role at the final commit. Also repeat `blind.py probe`, because its code changed after the last saved run.

**Medium**

4. **Coverage is checked by label only** (`scripts/daycases.py:18-21`). Add cases for the gaps in sections 2 and 3, and wrong readings for interest, confirmations and dates.
5. **`roles.py check` misses two things** (`scripts/mflib/roles.py:51`). A link to a folder is skipped, so linked expected results would pass. Any file named `MANIFEST.json` is ignored at every level, and the list itself is never verified.
6. **No role receives `OPEN.md`** (`evaluation/blind/roles/roles.json`). The builder does not learn what is open, and assurance does not get the list of things it must read the build for.

**Low**

7. RS-14 keeps two old conditions for opening only in a note. Say whether they are outside this contract.
8. `CONTRACT.md:3` mentions five decisions, but RS-19 and RS-23 are also decided differences. List them there.
9. The gate ignores an unanswered decision marked not material, and accepts any status that starts with "approved". Its test covers the function, not the command.

## Not verified
- The private cases, their results and the seal of the private folder.
- The box itself, for any role.
- That the author of the expected results did not see the reference model. Git shows only the order of the commits. The README says openly that this separation was an instruction, not a wall.
- The owner's approval, for which I have only the record in the contract.

## Re-check after the fixes

# Re-check of plan 28 at commit `47c0f58`

Compared with `0073552`. The review was read-only, and I did not open the private cases.

## Verdict: PASS WITH FINDINGS

Eight of my nine findings are closed and one is half closed. The three acceptance criteria are met. One gap in the test of RS-19 should be fixed before the build is judged.

## What I ran
- `uv run scripts/qarun.py 47c0f58 offline`: **PASS**, all six checks. This includes the unit tests for all 60 public cases, the reference model and the twelve wrong readings. Evidence: `results/qa/47c0f58-20270101-002144-offline/report.json`.
- I recalculated all 7 corrected and all 12 new public cases by hand from the contract. **All are right.**
- My permissions do not allow `roles.py`, `daycases.py` or `blind.py`, so I judged their results from saved output.

## The nine findings

| No. | Status | Basis |
|---|---|---|
| 1. Material questions left open | **Closed** | OD-06 and OD-07 are recorded as decided and carried into RS-05 and RS-17. EX-28a to 28d and EX-29a to 29c test them. What the contract says about the old system in both decisions matches the source. |
| 2. RS-19 not really tested | **Half closed** | EX-30 now catches the old gap, a closing recorded without its history. The opposite half is untested (new point A). |
| 3. No passing box run | **Closed** | `results/plan28/probes.txt` gives 108 of 108 for all four roles and for `blind.py probe`. For the last, the detailed record agrees: 108 held, none open, with the checksum of the current probe code. The roles have only their total line. |
| 4. Coverage gaps | **Closed** | Every gap I listed has a case, or is named in `OPEN.md` as something assurance must read. Five new wrong readings are caught. See point B for what is left. |
| 5. Folder check | **Closed** | Linked folders, deeper `MANIFEST.json` files and a changed list are found, each with a test. |
| 6. `OPEN.md` not given to roles | **Closed** | The author, the builder and assurance get it. |
| 7. Conditions for opening | **Closed** | Named as outside this contract. |
| 8. RS-19 and RS-23 in the decisions | **Closed** | Listed below the table in `CONTRACT.md`. |
| 9. Gate too weak | **Closed** | Every decision needs an answer, and the approval must name the version number. See point C. |

## Is OPEN.md honest now?
**Yes.** I compared its list with all public cases and found none that judges an open choice. The three "how to read it" notes follow from the contract and add no new decision. One old rule is missing from it (point D).

## New points

**Medium**

- **A. The other half of "together or not at all" is not tested.** Suppose a build saves the permanent history first and then fails to record the closing. The day is still open, but permanent history of it exists, which RS-19 forbids. No public case can show this:
  - `"history"` makes saving the history fail.
  - `"before record"` is now defined as stopping before *anything* is recorded (`evaluation/blind/roles/restart/CASES.md:22`), so it no longer reaches this moment.

  Add a fault "history saved, closing can not be recorded", with a case and a wrong reading. Until then, list it in `OPEN.md` under what assurance must read.

**Low**

- **B. Small gaps left in the cases.** No public case adds interest for another date. Month ends are tested on 31 January and 30 June, not in February.
- **C. The gate compares a version number, not the content.** `contract.json` changed after the version 2 commit (SC-21, case c) and the gate still passed. That change is harmless and is disclosed under `editorial`. A checksum of the approved text would make "exactly this version" true.
- **D. A failed later balance check.** In the old system a new balance check first withdraws the earlier confirmation, so the last run counts (`banking/cobol/BKCTL.cbl:77-79`). The contract has no way to withdraw one. I missed this in my first review. Name it in `OPEN.md`, or ask the owner.
- **E. The "old" text of RS-05 and RS-17 is the text of version 1, not the old behaviour.** It omits the two rules that OD-06 and OD-07 describe as observed. RS-17 also does not cite `BKORULE.cbl:115-119`, where one of them is found.
- **F. README is out of date.** It says the gate waits for a "material" decision; it now waits for every decision.
- **G. A list that is not valid JSON stops `roles.py check` with an error**, instead of reporting a finding (`scripts/mflib/roles.py:53`).
- **H. Record the removed probe result.** The evidence document should give the earlier result, 105 of 108, its cause and the fix.

## Acceptance criteria

| Criterion | Result |
|---|---|
| 1. Role inputs verified; private results unreadable for the builder; blocked access tested, including programs | **Met.** Based on the saved box runs, the folder tests and the detailed record of the general probe. |
| 2. Every obligation has an expected result; material questions block building | **Met.** Every obligation has at least one case. RS-19 is covered only in part (point A). |
| 3. A shared misreading can be caught; divergences and approvals recorded | **Met.** Twelve wrong readings are caught. The approvals say openly that recommended answers were accepted, and that OD-06 and OD-07 came from the review. |

The model and wrong readings for version 2 were committed before the new cases, and the scripts did not change afterwards.

## Not verified
- The private cases and the seal of the private folder. The saved output reports 19 of 19 in agreement and all twelve readings caught.
- The box runs for the roles, beyond their saved totals.
- The owner's approvals, for which I have only the record in the contract.
- What the separate author of the cases had seen. Git shows only the order of the commits.
