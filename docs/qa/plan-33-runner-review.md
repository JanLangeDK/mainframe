# Independent review of plan 33, second slice: the runner (2027-01-02)

Reviewer: the `qa` agent, read-only, no MVS, no sealed content, no paid run. It could run `qarun.py COMMIT offline` only; its examples were traced by reading, then reproduced and added as rehearsals by the implementer. Shortened.

| Round | Commit | Verdict |
|---|---|---|
| 1 | c715274 | PASS WITH FINDINGS, 3 high |
| 2 | 3022a1c | the repairs: PASS WITH FINDINGS; **the commit: FAIL**, because plan 34 had changed the checksums of plan 33 |
| 3 | 029bc32 | repairs of round 2: PASS WITH FINDINGS, none for plan 33 |

| Severity | Finding | Repair |
|---|---|---|
| high | The instructions of one arm hinted at "what is not settled" | the same wording for both |
| high | Answers about matching were read more strictly than others; slips of form ended an arm | one forgiving reader, one repeat; a verdict with a capital letter and questions that are no list are covered too |
| high | The checksums of plan 33 took in the folders of later plans | every plan has its own |
| high | The sealed cases had been changed after sealing | sealed again |
| medium | Time of the matching session was charged to the arm; results could be lost on a stop | given back; written down as they arrive |
| low | No rehearsal of a fault in the runner; a cut-off line of the provider could stop it | both covered |
| low, left | A score is provisional until a person has read the matches | written into the file |
