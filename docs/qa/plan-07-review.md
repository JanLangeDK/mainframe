# QA review of plan 07 (2026-12-30)

**Overall verdict: PASS WITH FINDINGS.** I found no path in the supported procedure where a request is lost, posted twice or stuck, except a full TRANIN (L2). The program logic is correct by reading, and the new scenario passes 32/32 on MVS. Two things are open before acceptance:
- The common suite has not been run with this build (M1).
- The .NET hand-over is incomplete (M3).

Reviewed: commit 78bbbfc (`plan-06...plan-07`), by reading. MVS evidence: `results/staging-b/online/20261230-141720` and its job output `results/staging-b/jobs/*JOB09738` to `*JOB09789`. I ran no MVS jobs.

## Findings

### Critical / High
None.

### Medium
**M1. Existing online and batch tests have not been run with the new OBDAYCK.**
- The evidence covers only `extract`, with at most 3 cards per day. The newest acceptance run (`results/acceptance/20261230-142639`) belongs to plan 06.
- `guards` (mixed days), `main` (P03 reject, restart) and `concurrent` (12 requests, the only case with more than one block of 10) all go through the changed step.
- By reading I expect no false refusal, but acceptance criterion 2 stays open until they pass.

**M2. The leftover tests do not check why BKBKUP was refused.** `scripts/onlinetest.py`, `refused_to_open`, compares only the exit code, so any failure of BKBKUP passes.
- `docs/reviews/evidence/plan-07-before.txt` shows the effect. With the old program, all five "BKBKUP refused" checks after the first say PASS, only because the day was already open.
- So the before-run proves the defect only for "no output". It does not prove it for the five simulated leftovers.
- I checked the new run by hand. All six refusals are genuine: `OBDAYCK REFUSED: INPUT AND EXTRACT DIFFER AT` ON0000000001 (twice), ON0000000002 (three times) and ON9999999999 (once), as expected for the six cases.
- Suggestion: assert the message and the id.

**M3. The .NET carry-forward deliverable is incomplete.** See the readiness section.

### Low
**L1. A blank card hides everything after it.** `banking/online/cobol/OBDAYCK.cbl:73` and `:112` use a card of spaces as the "no more cards" mark.
- With TRANIN = correct cards, one blank card, then another valid card of the same day, the final check reads the blank card and stops. The day opens and the last card is posted.
- OBEXTR never writes a blank card, so this needs a hand-made TRANIN. It is still an exception to "exactly its extract" in D-030.
- Suggestion: after the loop, test the two sequence numbers instead of the card text.

**L2. A full TRANIN blocks all transfers until someone enlarges it.** `banking/online/jcl/OBINIT.jcl` allocates `SPACE=(TRK,(5,5))`, unblocked, so at most 80 tracks (some thousands of cards).
- If one day has more, OBEXTR abends, everything is already E, and every repeat abends again. The data stays safe because the day is refused.
- DEMO says "run the same `day` again", which does not help here. State the limit and the repair in POC or DEMO.

**L3. DEMO gives two different instructions for a refused BKBKUP.**
- `docs/online/DEMO.md:38-39` says run `day` again (correct). The later row "`obank.py day` failed" says "In or after BKBKUP: `day DATE --restart`".
- Following the second is harmless: BKREST refuses with `DATE IS NOT THE DAY IN PROGRESS` (`BKORULE.cbl:92-95`). It does not help the operator, though.
- Suggestion: "BKBKUP refused: `day`; failed after the day was opened: `--restart`".

**L4. Outdated or missing documentation.**
- `docs/online/POC.md:60` still lists "Abends inside OBEXTR" as not tested.
- POC has no E01-E03.
- The plan file still says "Proposed — not started".

**L5. EXPECTED.md claims more than is proven.** `tests/online/EXPECTED.md` (last section) says the abend happens "when it closes its output".
- The log shows only `IEC031I D37-04 ... TRANOUT` and `ABEND SD37`, with both requests E. That also fits an abend at the second WRITE.
- The failing output was `&&LOST`, not the real TRANIN. "No output" comes from the empty TRANIN left by the reset.

**L6. The unit test does not protect the new DD statements.** `tests/unit/test_online.py`, `test_day_is_checked_before_it_is_opened`, checks only the order of the steps, not the VALID and VALREJ DDs.

**L7. Two messages can appear for one cause.** If BKVAL has not run after the extract, `OBDAYCK.cbl:63` and `:104` can both print. In the normal chain BKCTL refuses first. Cosmetic.

## Interruption points

"MVS" = seen in the job output. "Reading" = derived from source and JCL.

| Point | State left | Outcome | Basis |
|---|---|---|---|
| Before OBEXTR starts (JCL error, JOB09744) | All P; VALCTL and VALID empty | `day` again | MVS |
| Between CLRCTL and CLRVAL | VALCTL empty | BKCTL BACKUP refuses the date | Reading |
| First pass (CHECK-ONE) | Nothing changed | Repeat | Reading |
| Between REWRITE and WRITE of one request | That request E, no card | Refused; the repeat takes it again under its own id | Reading; "second request missing" simulated on MVS |
| Card written, but the VSAM update not yet on disk | Card present, request P | Extra card: refused; repeat | Reading |
| Between two requests | First E with card, the rest P | If the card reached TRANIN, input matches the E records and the day may open; the rest stay P for the next day. Otherwise refused | Reading |
| All taken, output not written (SD37, JOB09746) | Both E, no card | Refused (JOB09750), repeat, each posted once | MVS |
| Old, double or changed card in TRANIN | Rejected (V02, V08) or valid | Refused | MVS, simulated |
| BKVAL abends before or during output | VALCTL empty, or files incomplete | Refused by BKCTL or by the comparison | Reading |
| BKVAL run twice, second one abends | Mixed VALID and VALREJ | Opens only if together they equal the extract | Reading |
| OBEXTR run between BKVAL and BKBKUP | VALCTL empty | Refused | Reading |
| Another OBEXTR between OBDAYCK and OPEN | Not possible: BKBKUP codes SYSCTL `DISP=OLD` in its last step, OBEXTR needs SYSCTL | OBEXTR waits, then its CHECK refuses the open day | Reading (MVS data set enqueue) |
| BACKUP step fails after OBDAYCK | Day not open | `day` again | Reading |
| After OPEN | Input fixed; OBEXTR and BKVAL refused (JOB09770, RC 16) | `day --restart` | MVS |

## Other attacks tried

| Attack | Result |
|---|---|
| Request recorded between extract and day check | Stays P. OBDAYCK compares only E, so no refusal; the next day takes it |
| Lower id recorded later | A repeated extract writes in key order again. No false refusal |
| Day without requests | Both files empty, accepted. MVS: day 20261203 |
| More than ten requests | Blocking matches BKVAL (10 x 90). Not yet run (M1) |
| Rejected requests | BKVAL keeps card and sequence number in VALREJ, and the merge restores the order. Refusal cases with V02 and V08 ran on MVS. An accepted day with a genuine validation reject was not run; OBXFR already refuses everything BKVRULE would reject |
| Unusual characters in the text | Moved and compared as 80 plain bytes. The sorts use only id and sequence. No risk found |
| Amount | OBEXTR and OBDAYCK use the same MOVE and pictures, and OBXFR stores digits only |
| Date changed | A later, never completed day is taken over; OBDAYCK refuses if another day still holds a request |
| Impossible date | `obank.py day` refuses it. A single OBEXTR may take it, and the next correct day takes it over |
| Sequence 999999 as end mark | Not reachable: TRANIN holds only some thousands of cards |

**Previous semantics.** OBEXTR, OBSTAT, OBXFR, PENDREC and all batch programs are unchanged in the diff. Status meanings, pending totals and posting rules are unchanged. The only new behaviour is one more reason to refuse BKBKUP.

**Claims in D-030.** They hold, with the exception in L1. "Repair is always the same" also needs the exception in L2.

## Verification details
- **Figures by hand:** 1500.00 - 10.00 - 20.00 = 1470.00; 25000.00 + 30.00 = 25030.00; the total stays 27550.00. This equals the MVS balances after both days.
- **Good path on MVS:** BKBKUP JOB09769 has all four steps RC 0. OBSTAT printed `20261202 POSTED 0000002 REJECTED 0000000 RETURNED 0000000`. No IKF1xx or IKF9xx in the nine good-path jobs I searched.
- **Compile (JOB09738):** RC 4 with five IKF4072I-W (cards 160, 182, 199, 202, 205), a known harmless warning. The procedure code in the listing matches the committed source.
- **COBOL-68 rules:** followed. No read after end of file.
- **Can the suite fail?** Yes: 21/32 with the old program (limit: M2).
- **Offline:** 143 unit tests OK; `analyse.py --check` up to date, exit 0.

## Acceptance criteria

| Criterion | Status |
|---|---|
| All requests traceable; re-extraction gives the set exactly once, no omission or double posting | Met for the tested cases (MVS), other points by reading |
| Existing KICKS concurrency, debugger failure and batch restart tests still pass | **Open** (M1) |
| No unapproved dataset changes | Met by reading: no new datasets; the test job writes only TRANIN of the pilot |
| Bounded scope 1: lifecycle, date binding, identity specified | Met (D-030) |
| Bounded scope 2: BKBKUP cannot open on incomplete or mismatched data | Met, except L1 |
| Bounded scope 3: genuine and simulated failures distinguished | Met in EXPECTED.md (wording: L5) |
| Demonstration: two requests, interrupt, resume, each posted once | Shown by the scenario on staging copy b; not on the normal MVS |

## .NET-readiness verdict

**Not yet passed; one specific blocker (M3).**
- **Batch contract:** unchanged. TRANREC, validation, posting and reports are the same, so the C# version and the other batch versions need no change.
- **Rules and lifecycle:** P, E, A, R, date binding and recovery are described in D-030. Expected results are derived by hand in EXPECTED.md.
- **Blocker:** plan 07 must hand over the *extraction mapping*. It exists only as COBOL MOVE statements (`OBEXTR.cbl:93-102`); I found no PENDING-to-TRANREC field table in the documents searched. The interruption cases exist only as Python code in `onlinetest.py`, not as a machine-readable fixture.
- **To close it:** one short mapping table, and one data file with requests, leftover cards and expected outcome per case.
- **Intentional difference to record:** a modern version should take a request and write its batch input in one transaction. It must keep the visible result, not the refuse-and-repeat mechanism.

## Not verified
- `main`, `guards`, `concurrent`, `banktest` and `regress` with this build. I did not re-run `regress.py`, because MVS jobs were excluded.
- A real abend in the middle of the real TRANIN, a killed OBEXTR or BKVAL, and an MVS crash.
- More than ten requests, a full TRANIN or a full PENDING.
- Whether a PENDING left open by a killed session needs VERIFY before OBDAYCK (BKBKUP has none). After the SD37 abend it was read correctly (JOB09750).
- Installation on the normal MVS. OBDAYCK must be rebuilt there together with the new `obank.py`; with the old load module the new check is silently missing.
- `results.json` names commit 9f5d136, which I could not compare with 78bbbfc. For OBDAYCK the compile listing settles it.
