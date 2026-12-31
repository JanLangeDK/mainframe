# Plan 23: bounded AI trials — accepted 2026-12-31

| Item | Value |
|---|---|
| Approval | the owner, 2026-12-31: six runs, at most 30 USD |
| Runs | T11 and T12 x single, director, director-qa; claude-sonnet-5-6; base c45ffd5, harness 65f21fd; none repeated |
| Cost | 5.05 USD reported for five runs; the sixth reported none (cap 5 USD) |
| Results | evaluation/RESULTS.md |

## Criteria
| Criterion | Result |
|---|---|
| Batch completes or is explicitly inconclusive, clean teardown and evidence, no unapproved spend or leaked data | five runs finished and passed; one ended at the time limit and counts as failed. The comparison of a required QA is inconclusive, and RESULTS.md says so. No access outside the sandbox was recorded |
| Both demonstrations verified afterwards | walkthrough 27 screens on staging copy a (results/staging-a/smoke/20261231-103817.txt); `webtest.py demo`, also confined (results/qa/eaf0d30-20261231-104551-web-demo); offline checks; the normal MVS answers `status.py` |

## Evidence
- No program of the bank, no JCL, test or expected result changed in this plan: only documents. The complete suite was therefore not repeated; the last one is 53 of 53 at 410048a.
- The tasks did not use MVS, so no load module had to be restored.
- Grades: results/eval/<run>/grade.json, given by an agent that was not told the variants; three reports gave them away (docs/qa/plan-23-grading.md).

## Independent QA
docs/qa/plan-23-review.md: passed with findings. The most important one: the first text of RESULTS.md told the failed run in the wrong order (the rule was changed before the test, not because of it). Corrected, as are the other findings.
