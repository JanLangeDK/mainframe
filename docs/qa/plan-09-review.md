# QA review of plan 09 (2026-12-30)

Independent, read-only, two rounds. Summary of both reports by the implementer; findings by reading the code unless evidence is named.

## Round 1, first version: FAIL
The programs and all tested scenarios worked (58/58), but the documented repair procedures had gaps when something fails a second time.

| Finding | Severity | Problem | Resolution |
|---|---|---|---|
| H1 | high | OBPENDX copied out, deleted and loaded back: stopped halfway, the repair could not run, or restored an older copy over new requests | rewritten: new file first, PENDING replaced by a rename; OBPENDR for a missing rename; both stops tested |
| H2 | high | a partly loaded PENDING had no control record, and OBRECTL then hid the loss | cannot come from a failed job any more |
| H3 | high | after OBRECTL numbers began at 1: a new transfer equal to old request 1 was reported as recorded before | OBRECT goes on after the highest number; tested with an equal transfer |
| H4 | high | OBDONE was named as the check of a day completed just before a crash, but it does not check the master | RUNBOOK: BKREC, latest history, then OBDONE with RC 0; tested, also with a lost master update |
| M1 | medium | "killed during posting" was not proven: BKPOST had only just been read | wording |
| M2 | medium | the lost job was discarded without asking JES2 | RUNBOOK step 2 |
| M3 | medium | killing Hercules is not a power failure (`fsync=0`) | stated as a limit |
| M4 | medium | OBRECTL opened the view before OBDONE | view stays closed, next day refused; tested |
| M5 | medium | size of PENDING fixed | `--records` |

The change of `crash_confirmed` after its first run (every confirmed transfer survives -> all older than 15 s survive) was judged a justified correction:
the first expectation cannot be met by this disk emulation, and the loss is stated openly.
The expected results of the cases boundary and february were derived again by hand and match.

## Round 2, commit 15533b5: PASS WITH FINDINGS
H1-H4 closed, no critical or high risk found in the new design.

| Finding | Severity | Resolution |
|---|---|---|
| N1 the path "day was completed" had not been run | medium | scenario `completed`; history of the day is part of the check |
| N2 after a crash in the middle of the switch OBPENDR could name an incomplete file | medium | RUNBOOK: the control record is copied last; without it restore the backup |
| N3 volume full: no way out documented | medium | RUNBOOK |
| N4 result of VERIFY hidden in OBPENDX | low | order changed |
| N5 issued, unused numbers are given out again; empty file has no next step | low | RUNBOOK |
| N6 unit-test count of an old run changed in HANDOFF | low | restored |
| logon helper: a workaround, silent, used in too many places | - | only at logon, and it prints a note |

**.NET-readiness:** batch contract unchanged, 19/19 cases on the modern versions. Not to be copied into .NET: the loss of confirmed requests in the last
seconds before a crash, and the reuse of lost numbers.
