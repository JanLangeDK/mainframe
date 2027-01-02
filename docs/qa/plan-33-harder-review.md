# Independent review of plan 33, protocol version 3: the harder task (2027-01-02)

## The expected results
A second author (an agent in a folder with the request, the form, the owner's answers and the inputs only; kept apart by instruction, not by a wall) worked out all 30 results from the texts, with a calculation of its own and eight accounts by hand before running it. `scripts/mflib/harder.py`, written by the implementer, agrees on 30 of 30. The author is a model of the same family.
The second author named four wordings of the first draft that allowed two readings. They were sharpened; no result changed by that. Eight accounts were changed afterwards for finding 3 below, and all 30 were worked out again.

## The review
Reviewer: the `qa` agent, read-only, no MVS, no sealed content, no paid command. It could run `qarun.py COMMIT offline` only; the rest was read and traced.

| Round | Commit | Verdict |
|---|---|---|
| 1 | 99761c0 | PASS WITH FINDINGS, three medium: repair before a try |
| 2 | f85ffef | PASS WITH FINDINGS, two medium, **repaired after this last review** |

The reviewer worked out eight cases by hand before looking at the results, and eight after: all right. It found no way to spend money without an approval.

| No | Severity | Finding | Repair |
|---|---|---|---|
| 1 | medium | A try in which one arm was stopped by a limit could say "fits" | no verdict unless both ended by themselves |
| 2 | medium | The money limit was tight and would hit B first; an answer that is too long counted as a fault of the harness | 3.20 instead of 1.70 USD and 45 instead of 30 minutes, for both; a cut-off answer ends the run as "budget" (rehearsed) |
| 3 | medium | One open point decided 15 of 22 hidden cases, and its answer contradicted the request | the request says "normally"; the point decides 7 cases, all open points together 14 |
| 4 | low | An arm that left its box in the last run no longer gave a failure code | repaired |
| 5 | low | A used approval was known from the folder of version 2 only | approvals count per version and are 0; a block also needs sealed variants of the harder task |
| 6 | low | The range could be changed after a try | `freeze` refuses after any paid run of the version |
| 7 | low | Missing tests, a broken message, wording, documents behind | repaired |

Round 2: all eight changed cases worked out by hand before looking, all right; 4 USD per run and 8 USD for a try confirmed as upper bounds at list prices.

| No | Severity | Finding | Repair |
|---|---|---|---|
| 1 | medium | A run that left no answers at all could still give "fits" | no verdict |
| 2 | medium | A second block could have used the same two sealed variants again | refused |
| 3 | low | An approval would have passed to the next version | tied to its version |
| 4 | low | An earlier cut-off answer could explain a later fault of the harness | only answers of the same session count |
| open | low | How the real client reports a cut-off answer was not seen; rehearsed with a stand-in only | |

Ten deliberate faults in complete copies, checksums renewed first, at 22974d2 (an approval ignored, used twice or passed on; used variants; a stopped or empty run judged; freezing after a try; an old answer blamed; a wrong rate): each found by the test that is meant for it; an unchanged copy passes. A first attempt used incomplete copies, in which the unchanged one failed too; it proved nothing and was repeated.

## Version 4 (same day)
Three more open points and ten changed cases. The same second author worked out all 30 results again from the texts, six by hand before running its calculation; `harder.py` agrees on 30 of 30. Two wordings (when a student's interest is rounded and compared) were sharpened after its remarks, with no change of a result. To save cost there was **no further round of the reviewer**: refusals and limits are the code that was reviewed, with lower limits; new are the rule for "hangs on too few points" and the three rules in `harder.py`, both covered by tests and controls.
