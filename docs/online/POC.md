# KICKS proof of concept: scope and acceptance criteria (D-022)

Approved by the user 2026-12-29 for installation and a minimal proof of concept only. Results: see the end of this file.

## Scope
Four screens (menu, account inquiry, transfer request, transfer confirmation or error) as CICS-style COBOL and BMS maps
under KICKS 1.5.0, with synthetic data in their own datasets (`HERC02.OBANK.*`). The existing batch programs validate
and post. The existing banking application and its datasets (`HERC02.BANK.*`) are not modified.

## Acceptance criteria
| Id | Criterion |
|---|---|
| A01 | Application starts and every screen can be reached and left through s3270 |
| A02 | Valid account inquiry shows the posted balance and pending transfers separately |
| A03 | Invalid account inquiry is refused with a message |
| A04 | A valid transfer creates exactly one pending record and changes no balance |
| A05 | An invalid transfer creates no record |
| A06 | A resubmitted request (same request id) does not create a second record |
| A07 | Two independent terminal sessions submit concurrently: no record lost or duplicated |
| A08 | An abend before the write leaves no record |
| A09 | An abend after the write leaves exactly one record, and the user can find out which case applies |
| A10 | Pending records survive logoff and logon |
| A11 | The existing batch validates and posts the pending transfers; rejected ones stay traceable with their reason |
| A12 | An interrupted batch is restarted, and repeated batch execution posts nothing twice |
| A13 | Online and batch use of the same file at the same time fails safely, without damage |
| A14 | Balances equal expected results calculated independently of the programs |
| A15 | The existing banking and payroll regression suites still pass |

## Stop conditions
KICKS does not install cleanly; the licence prevents the use; existing functions are damaged; concurrent submissions
lose or duplicate records; transaction integrity or recovery cannot be shown; QA has unresolved critical findings;
unexpected system modifications or additional licensed software are needed.

## Results (2026-12-29)
Expected values: tests/online/EXPECTED.md (by hand, recalculated independently by QA). Run: `scripts/onlinetest.py`;
evidence in results/online/ (local). Numbers of the final run: docs/HANDOFF.md.

| Id | Result | How it was tested |
|---|---|---|
| A01-A06 | pass | s3270 sessions; also operated once through the real c3270 program |
| A07 | pass | HERC01 and HERC02: 5 transfers each, interleaved (10 records); both submit one id (1 record); the same while one task is held by the debugger just before its WRITE (1 record) |
| A08, A09 | pass | task abended by the KICKS debugger just before and just after the WRITE; terminal line dropped at submission |
| A10 | pass | logoff, logon, record still shown |
| A11, A12, A14 | pass | 6 requests incl. a rejection and an overdraft fee; batch interrupted after BKPOST and restarted; day, extract and status job repeated or run at the wrong moment |
| A13 | pass | batch job waits for the session; session start refused while a batch job holds the files |
| A15 | pass | banktest 12/12, regress 6/6 |

QA round 1 found three real errors, each reproduced on MVS before the fix (scenario `guards`): a transfer posted twice when
OBDONE for a day was repeated after the extract for the next day; a mistyped date blocked all transfers; a 12-digit amount
could be recorded as a small one. Round 2 found two more by reading, both only with single jobs of two days mixed up
(double posting; a request stuck for good). Cause: input validated before a newer extract could still be posted. OBEXTR now
empties it, and the pilot's BKBKUP refuses to open a day whose validated input is not of that day (OBDAYCK). Round 3: an
extract for one day and batch jobs for a later one left a request stuck; OBDAYCK now refuses that too. All findings:
docs/qa/online-pilot-review.md.

### Not tested
- A KICKS session killed from outside (operator cancel, MVS crash) while a file is open. The jobs run IDCAMS VERIFY first,
  but its effect in that situation is unproven. In one manual try the
  attention key did not end KICKS (no saved evidence).
- (Abends inside OBEXTR, OBSTAT and the refresh are tested since plans 07 and 08: tests/online/EXPECTED.md.)
- PENDING full; control record damaged; more than two users.
- Restore of the backup taken before KICKS; installation from zero with INSTALL.md.

### Limits and risks
- KICKS has no rollback, journal or backout. The design needs none, because a transfer is one record written once.
  More complex transactions (two records that must change together) would not be safe on it.
- Files are shared by an enqueue per task: one user at a time touches a file. Users wait for each other.
- Online use and batch exclude each other. A forgotten session holds the batch up. If `obank.py` stops after 600 s the
  job is still queued and runs later: end the session, wait for the job, only then continue.
- Balances shown are those of the last completed batch day; funds are checked when posting.
- The inquiry reads every request ever made: 0.2 s for 3,000, 0.8 s for 12,000, 1.8 s for 30,000 (measured by hand with
  tests/online/OBVOLG.cbl, times not saved). KICKS stops a task after 5 s, by extrapolation at about
  80,000 requests. Needs an archive or an index before real volumes.
- Use `obank.py day` and `day --restart`, never single batch jobs. BKPOST does not check that its day was opened or already
  posted (as in the core batch): run twice by hand it should post every transfer twice, and reconciliation would pass,
  because it compares only the total of all balances and a transfer does not change the total (QA R3-2, by reading).
- No authorisation: any TSO user who can start the application can request a transfer from any account. User and terminal
  are recorded.
- KICKS is a one-person product from 2014 without warranty or known updates.

