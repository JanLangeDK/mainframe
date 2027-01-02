# Independent review of plan 34: decision packets (2027-01-02)

Reviewer: the `qa` agent, read-only, no MVS, no sealed content, no paid run. It could run `qarun.py COMMIT offline` only; its examples were traced by reading, then added as controls and run by the implementer. Shortened.

| Round | Commit | Verdict |
|---|---|---|
| 1 | 3022a1c | **FAIL** |
| 2 | 029bc32 | PASS WITH FINDINGS, one medium |
| 3 | 7d07539 | PASS WITH FINDINGS, low only |

The reviewer judged all 12 public issues before opening the key and agreed with class and role of all, and with the answer of the 8 that documents settle.

| Severity | Finding | Repair |
|---|---|---|
| high | Citing every document counted as proof, so a lucky guess was right | at most two documents beside the needed ones |
| medium | A question to the wrong person was tolerated when it was not needed | "wrong role" |
| medium | Two packets for one issue, a person's other decision and a new document were not noticed by the gate | each has a control |
| medium | The hypothesis was nearly true by construction | reworded; what follows by itself is in the limits |
| medium | A recommendation against the documents was not scored | "misleading recommendation", also when asking was not needed |
| medium | A test named a case that it did not test | rewritten |
| low | The same action could run twice | refused |
| stated | The gate can not see that an agent settled something wrongly; a person can not overrule what has already run | in the protocol |
