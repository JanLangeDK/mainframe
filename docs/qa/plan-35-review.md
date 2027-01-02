# Independent review of plan 35: register of knowledge (2027-01-02)

Reviewer and limits as in plan-34-review.md.

| Round | Commit | Verdict |
|---|---|---|
| 1 | 029bc32 | **FAIL** |
| 2 | 7d07539 | PASS WITH FINDINGS, two medium |

The reviewer checked the public key against the sources for all 12 topics and agreed.

| Severity | Finding | Repair |
|---|---|---|
| high | The register named its own owner: an agent could write itself in and settle a contradiction | the owner comes from the pack |
| high | A contradiction reported as "unknown" counted as seen | "missed"; only one named with both sides counts |
| medium | A right value with any line was accepted | at least one needed line, not buried |
| medium | Invented topics and impossible fields were ignored | not accepted |
| medium | A contradiction without any source was accepted | "unsupported" |
| medium | A wrong owner hid a false claim | the false claim is named first |
| low | One side of a contradiction could be any line; odd entries stopped the scorer | repaired |
| stated | The second author agrees on value and status, not on the lines | in the protocol |
