# Independent review of plan 33, first control slice (2027-01-02)

Reviewer: the `qa` agent, read-only, no MVS, no sealed content, no paid run. It could run `qarun.py COMMIT offline` only; its counterexamples were traced by reading. They were then added as controls and executed by the implementer. Shortened from the reviewer's three reports.

| Round | Commit | Verdict |
|---|---|---|
| 1 | 83bc18d | **FAIL**, repairable: the scorer accepted records that the protocol forbids |
| 2 | d37f643 | PASS WITH FINDINGS, none critical or high |
| 3 | e074a36 | **PASS WITH FINDINGS**, two low, not blocking |

## Findings and what was done
| No | Severity | Finding | Repair |
|---|---|---|---|
| 1 | high | A failed review could be bypassed in three ways | after "fail" only a return or an end; a return must go to a stage that makes something, with new work |
| 2 | high | Scripted records with token numbers were comparable; zero counted as reported | both clocks must be real; a scripted record may not claim tokens, cost or a person's time |
| 3 | high | Wrong rule labels in the public cases, so errors were put down to other rules | labels corrected (no result changed); a rule counts as broken only when all its cases fail; a control demands the exact rule |
| 4 | high | "better or cheaper", no threshold, tokens undefined, limits open | two hypotheses, decision rule, cost defined; what is still open is listed as mandatory before a run |
| 5, 6 | medium | Further false acceptances; malformed records crashed | strict form check, more rules for stages, people and clock |
| 7 | medium | The same question twice was refused | allowed, counted as needless |
| 8, C | medium | B and C differ in more than handovers; most roles of B never see the request | disclosed in the protocol as part of the treatment |
| 9, 10, 11, D to I | low | Wording, freezing at any time, rounding of times, a control that tested something else | repaired |
| A, B | medium | What a stopped run counts; adding blocks until it fits | counts 0; exactly three blocks; chance of a false support stated (7 of 64) |
| last 1, 2 | low | An honest "failed" counted less than a false "delivered"; unreadable records had no number | repaired in 6a242b0, **after the last review** |

Worked out again by the reviewer: all 20 public results and all 20 labels, right.

## Not reviewed
The sealed tasks, the output of `private`, direct runs of `process.py`, MVS, the .NET bank, the suite, the demonstrations, commit 6a242b0 and the closing documents.
