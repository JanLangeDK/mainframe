# QA review of plan 10 (2026-12-30)

Independent, read-only, two rounds. Summary of both reports by the implementer; "by reading" means not executed.

## Round 1 (7cdcc8c): PASS WITH FINDINGS
No path through the normal screens shows or changes data without a decision of OBAUTH.

| Finding | Severity | Problem | Resolution |
|---|---|---|---|
| H1 | high | after a crash a number can be in the list with status I although the teller saw RECORDED; the RUNBOOK called it "there", so nobody would enter it again | RUNBOOK step 5; `crash_confirmed` finishes such numbers |
| M1 | medium | the KICKS debugger (KEDF) shows records of other users | limit, written down in D-033 |
| M2 | medium | a TSO user can read and change the datasets or start KICKS with an access list of his own | limit, written down in D-033 |
| M3 | medium | the supervisor who recorded a teller's request was stored but shown nowhere | result screen and OBLIST show it; tested |
| M4 | medium | duplicate or unsorted access cards were found only after the old list was deleted | OBACCS refuses them first; four wrong lists tested, the old list still works |
| M5 | medium | no machine-readable fixture | tests/online/access.json, read by the test |
| L1-L6 | low | weak tests, unused numbers take space, messages, a comment | fixed, except: unused numbers (plan 11); a message tells that a number of another user exists (accepted) |

## Round 2 (b1668a5): PASS WITH FINDINGS, all low
- N1, N2, N3 (fixture only partly used, supervisor column and "no number issued" not proven): fixed in 743406b; a unit test compares the fixture with the installed list.
- N4, not tested on MVS: access file missing, an unknown role inside the file, OBACCES during a session, a teller submitting under another user's number.
  By reading they fail safely.
- N5: the limits of M1 and M2 were written after the user had approved the roles. They are to be told to the user, not counted as approved.
- .NET-readiness: PASS, if the record states the unchanged batch contract and the results of all six modern versions. It does.

## After round 2
The crash test of a batch day failed once: the crash had also undone the opening of the day, and MVS rightly refused the restart. The test did not follow
the RUNBOOK there; corrected in fe91a0c.
