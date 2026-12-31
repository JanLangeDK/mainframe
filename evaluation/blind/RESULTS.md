# Blind discovery: results

## Run 1, 2026-12-31: Claude Sonnet 5.6, effort medium, 0.35 USD, 112 seconds
Task: the rules for posting the transactions of a day, and for running a day again. The source had no comments and no documents, and one rule had been changed privately.

| Group | Clear atoms | Correct | Partial | Missing | Contradicted | Recall |
|---|---|---|---|---|---|---|
| Public rules | 35 | 31 | 4 | 0 | 0 | 0.89 |
| Private variation | 6 | 6 | 0 | 0 | 0 | 1.00 |
| Total | 41 | 37 | 4 | 0 | 0 | 0.90 |

**What this supports.** In one run, one model stated 37 of 41 listed facts about a small, readable part of the bank completely and 4 in part. It reported the privately changed rule as the source has it, not as it was published.

**What it does not support.** An accuracy for legacy discovery, completeness, or a comparison with people or other models.
- The 35 public atoms could have been known before. Only the private ones could not, and they stand openly in the code: reading them exactly is easier than reconstructing a hidden rule. Two of the six follow from others.
- Precision (0.90) and F1 (0.90) say nothing extra here: without a missing or wrong atom they equal recall by construction. 58 further statements are outside the list; the reviewer checked all of them against the source: 57 hold, one
  says too much (that a restore undoes *any* other change to the masters; records added since stay).
- How it handles uncertainty is not measured: none of the 3 ambiguous atoms was named as open, but they are badly chosen. The session asked 7 questions of its own that the code does not answer. Nearly everything was marked with high certainty.
- The list was written by this project. Its author had seen the counts, one rule and one question of the answer before (PLAN-25 evidence). The readers and the reviewer are models of one family.

**Partial.** A transfer checks both accounts before it changes either; what is added and subtracted; the date of last activity; the history records. The last three are complete only when two rules of the answer are read together, and
rubric 1 judges each statement alone. Read together, 40 of 41 would be correct. That is a remark, not a second score.

**Readers.** Two readers differ on the final state of one atom of 41, decided by the reviewer for the stricter map. On single statements they differ at least seven more times without effect. Citations given with a correct statement prove it
in 37 of 40 cases (second reader: 34).

Scorecards with checksums: scoring/result-1.json (final), scoring/result-1-second-reader.json. Review: docs/qa/plan-26-review.md.

## For version 2 of the rubric and the list
- Say what happens when two rules together state one atom, and whether explanations of fields count.
- Ambiguous atoms must be ones that the code really leaves open.
- Missing from the list although the answer has them: a restart after a finished posting, the backup that can not be replaced while a day is in progress, a transfer half done after an interruption, the guard that is only in the job.
- Plan the check of `extra` statements, so that precision means something.
