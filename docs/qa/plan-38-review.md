# Independent review of plan 38: one skill for many branches (2027-01-02)

Reviewer: a second `qa` agent, limits as in plan-34-review.md.

| Round | Commit | Verdict |
|---|---|---|
| 1 | 029bc32 | **FAIL** |
| 2 | 7d07539 | PASS WITH FINDINGS, two low |

The reviewer worked out all five public branches from the standard before opening the key and agreed with every result, line and question.

| Severity | Finding | Repair |
|---|---|---|
| high | **The new test file had replaced an older one of the same name** (tests/unit/test_skills.py of plan 16: which skills may change data) | restored unchanged; the new one is test_skill_experiment.py. No other older test or file was replaced |
| medium | A needless question beside a right answer was accepted | refused |
| medium | 0.5 and 0.50 were different settings | the same |
| medium | Use of the skill depended on what the answer said | from the log alone; the claim is kept beside it |
| medium | Who named the local setting but worked with the standard was not seen as making things uniform | seen in the results |
| low | A false claim could be called true; two sentences disagreed | repaired after the last round |

## The standard, read by the curator of the sealed branches
Thirteen places that were open or easy to misread. Seven occur in the cases and are now written down in `standard.json` (no expected result was changed). Six do not occur: a sheet that mixes an allowed and a forbidden setting, what to ask when somebody else approved a sheet, two sheets of which one does not hold, sheets that complete each other,
calendar or banking days (now: calendar days), negative amounts and other currencies.
