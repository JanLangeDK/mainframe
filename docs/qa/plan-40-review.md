# Independent review of plan 40: one controlled improvement, and the research report (2027-01-02)

Reviewers: two `qa` agents, limits as in plan-34-review.md.

| Round | Commit | Verdict |
|---|---|---|
| 1 | 029bc32 | **FAIL** |
| 2 | 7d07539 | PASS WITH FINDINGS, two medium; report: PASS WITH FINDINGS, three medium |
| 3 | cf8c583 | PASS WITH FINDINGS, one medium, **repaired after this last review**; report: PASS |

| Severity | Finding | Repair |
|---|---|---|
| high | Somebody who had seen the fresh cases could propose the change | only the proposer proposes, and never sees them |
| medium | Any text could be put in use with the proof of another | the cycle keeps the texts and judges exactly these |
| medium | The checksum of the judge left out cases, keys and the rule in memory | all included |
| medium | Fresh cases could be used again after a judgement that broke off | used up at once |
| medium | The judge could look at the fresh cases before judging | only inside the judgement |
| medium | A text could be changed between judgement and decision, or the old text before the judgement | checked at each step |
| medium | "One change" were three | the example changes one point: 1 to 2 of 4 right |
| medium | Cases were released without the curator; refusals were not written down | repaired |
| stated | The written state is plain text; roles are names; a new cycle begins with fresh cases | in the protocol |

Report: too strong words ("every", "most of the known cost", "all tasks") replaced, figures with their exact scope. The reviewer compared every figure with its source except those that need the sealed cases.
