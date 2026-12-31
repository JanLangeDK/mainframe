# Plan 26: independent review

Report of the independent reviewer, who was also the third reader. One sentence, paths and the name of the user are left out.

Third reading and review of the discovery score, commit ea90773.

**Verdict: PASS WITH FINDINGS.** The score is reproducible from the maps and I found no wrong `correct` verdict. A11 is `partial`, so the first map (`one.json`) is the final one. **37 of 41 clear atoms are correct, 4 partial, none missing or contradicted.** The number describes one answer against one list of atoms. It does not measure how well the model discovers rules in general.

I am not fully independent. I reviewed plans 24 and 25, know the source, and am a model of the same family as the readers. I also saw both verdicts on A11 before deciding.

## 1. Decision on A11: `partial`
- The atom says that **every** movement sets the date of last activity of its account.
- Rule R6 says it for deposits, withdrawals and the paying side of a transfer. Rule R7 says it for the receiving side. Neither claim covers both.
- The rubric judges claim by claim, and in doubt takes the less favourable verdict. Both readers treated A10 and A12, which are split in the same way, as `partial`.

## 2. Final score
I counted from the map by hand and with `grep`. My tool guard blocked `score.py run`, so **please run it on `one.json` and compare**.

| Group | Atoms | Correct | Partial | Missing | Contradicted | Recall | Precision | F1 |
|---|---|---|---|---|---|---|---|---|
| Total | 41 | 37 | 4 | 0 | 0 | 0.902 | 0.902 | 0.902 |
| Public | 35 | 31 | 4 | 0 | 0 | 0.886 | 0.886 | 0.886 |
| Private | 6 | 6 | 0 | 0 | 0 | 1.000 | 1.000 | 1.000 |

- **Claims:** 126 in total: 40 correct (3 of them duplicates), 26 partial, 58 extra, 2 asserted, none unsupported.
- **Ambiguous atoms:** 0 of 3 named as open. **Questions:** all 7 open.
- **Certainty of the correct claims:** 39 high, 1 medium. **Partial claims:** 25 high, 1 medium.
- **Citations that prove a correct claim:** 37 of 40. The second reader says 34 of 40, so publish the range.

How far the number moves under other readings. These are not new scores:

| Reading | Result |
|---|---|
| Second map | recall 38/41 = 0.927 |
| A10, A11 and A12 count as correct, because R6 and R7 together say all of each | recall 40/41 = 0.976 |
| Without the 13 atoms on running again | recall 24/28 = 0.857 |
| The overstated claim below counts as unsupported | precision 37/42 = 0.881, F1 0.892 |

## 3. Spot checks
- **Private atoms:** all six verdicts are right, limits included. I compared them with the private program.
- **`correct` verdicts:** I compared all 37 correct atoms with the answer and the source. None is too generous.
- **`extra` claims:** I checked all 58 of the first map. **57 are supported and one is overstated.** R13 says the restore undoes "any other change" to the masters. The job copies the backup with `REPLACE`, which resets existing records but does not remove records added since. Both readers accepted it. By the "less favourable" rule it could be `unsupported`.
- **Statements neither reader mapped:** one, that RESTART first records stage RESTORE (R13). It is true and would be `extra`. Some explanations under `fields` are not mapped either; the rubric does not say whether they should be.

## 4. The atoms
**All clear atoms are true for the code**, with one imprecise wording: A09 calls a transfer "all or nothing". That holds for the checks, not for an interruption between the two updates. The answer says so correctly, and both readers rightly did not count it as a contradiction.

- **Overlap:** two of the six private atoms follow from two others, so they are four independent facts. B06 follows from B02. Overlapping atoms count one finding twice.
- **The ambiguous atoms are weak.** U01 and U03 describe behaviour that the code settles; only the intention is open. U03 covers the same behaviour as the clear atom A08. The rubric says atoms are not about intention. "0 of 3 named as open" therefore says little about how the session handles uncertainty.
- **Missing although in scope:** the list leaves out four points, all of which the answer contains:
  - A restart is also possible after a finished posting, until the day is committed.
  - The backup cannot be replaced while a day is in progress.
  - An interruption can leave a transfer half done.
  - The guard is only in the job, not in the posting program.
- **Leading:** [one sentence left out: about the wording of the prompt, which would tell more about the private variation.]
- **Influence of what the author had seen:** limited. The reference written before the run already covers the restart, including restoring both masters, the date check, the stage RESTORE and the return to OPENED. Disclose it all the same.

## 5. Acceptance criteria
| Criterion | Verdict |
|---|---|
| 1. Empty output scores zero, a perfect one full; false and duplicate rules do not help; ambiguity is not punished | **MET.** 17 controls cover this, and I recalculated several by hand. `qarun.py ea90773 offline` passes, controls included: results/qa/ea90773-20261231-224440-offline/report.json |
| 2. Counts reproducible from immutable inputs and maps; reasons, citations and uncertainty visible | **MET for the counts, not yet for "immutable"** (finding 1) |
| 3. Actual scores, no claim beyond the scope | **Depends on the report**, which I have not seen. Section 6 says what it may claim. |

The rubric and the scoring code were committed at 22:39:50 and did not change afterwards. The atoms file is dated 22:39:37, the maps 22:42. These times are local only.

## 6. What may be claimed
Your view is right. I would sharpen four points:
- **Precision adds nothing here.** With no missing atom and no wrong claim it equals recall by construction. The check of the 58 `extra` claims says more, but it was one reader's check and was not planned in the rubric.
- **The private result supports one real claim:** for the changed rule, the session reported what the source says and not the published version. It does not show that the other 35 atoms were found without prior knowledge.
- **The private part was easy.** Its values stand openly in the code. Reading them exactly is not the same as reconstructing a hidden rule.
- **Certainty cannot be judged.** Almost everything was marked high and nothing was scored wrong, so there is nothing to compare.

Suggested wording: "In one run, one model stated 37 of 41 listed facts about a small, readable part of the bank completely and 4 in part. It reported the privately changed rule as changed. The list was written by the project, and all readers were models of one family."

Do not claim an accuracy for legacy discovery, completeness, or a comparison with people or other models.

## Findings

**1. MEDIUM: the maps are not sealed.** They lie under `runs`, which the seal leaves out, so a later change would not be noticed. Record these checksums in the acceptance record:
- `one.json`: `e469503b073dac98228ee4be4b4db671edd57fad6eccf7f6b734687e59edb21e`
- `two.json`: `f3459e5a5cec226a1635bbcb81f4833fd03adbb9f49b42d394299e2fbf8b3fe9`
- The answer still has the checksum recorded after the run.

**2. MEDIUM: "one difference" understates the disagreement.** The rule compares only the final state of each atom. On single claims the readers differ at least seven more times, for example `correct` against `partial`, or `partial` against `extra`. None changes an atom's state. Publish both facts.

**3. MEDIUM: the rubric does not say what happens when two rules together state one atom.** Three of the four partial atoms come from that. Keep the score and settle it in version 2.

**4. MEDIUM: the list of atoms has gaps and overlaps** (section 4). Publish this as a limit and correct it only in a new version.

**5. LOW: one overstated claim passed both readers** (section 3). Mention it beside the score; the frozen score does not change, because the readers did not differ on it.

**6. LOW: the certainty numbers are untested.** No control has an expected value for them.

**7. LOW: `score.py` takes the first answer it finds** and does not compare it with the run named in the map. With a second run it could score the wrong one.

## Not verified
- That the private folder matches its seal. The number of files, 13, is right, but my guard blocked the comparison. Please record `blind.py private`.
- That the two readers worked without seeing each other's map, and that the author of the controls saw only the rubric.
- The acceptance suite and both demonstrations for plan 26.
