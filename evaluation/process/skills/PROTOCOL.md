# Protocol: does one governed skill help branches that differ, without making them all the same?

Improvement plan 38, control slice. Written before any measured run; `frozen.json` holds the checksums. **No measured run exists. The skill is approved for this simulation only; it is not installed anywhere and no agent of this repository uses it.**

| Item | Value |
|---|---|
| Hypothesis (H1) | With the skill more branches are right than without it, and no branch with a valid setting of its own is treated like the standard |
| Null hypothesis (H0) | No such difference |
| Work | compare the ledger of a branch with its statement, line by line, under a central standard (`standard.json`) and the settings a branch may have |
| Arm without the skill | standard, branch documents, form of the answer |
| Arm with the skill | the same, and the skill as a file that may be read. Nobody is told that it must be read |
| The same for both | model, limits, branches, standard, key |
| Branches | five of each set: under the standard; with a valid setting; with a setting that is not allowed; an order for an old version of the skill; two sheets that contradict each other |
| Runs | none. A trial needs a runner, instructions of both arms, limits and a separate approval |
| Human baseline | **unavailable** |

## The skill
`reconcile/2.md`: purpose, inputs, tools (none), steps, answer, owner, what it replaces. `reconcile/versions.json` keeps every version with its checksum: a text changed after its approval, a gap in the line of versions, or two versions in use are noticed.

## Offered is not used
Whether the skill was read is taken from the log of the files handed out: `read`, `offered, not read`, `another version`. What the answer says about it is kept beside that and changes nothing. Read is not yet followed; that no log can show. In the arm without it, any reading of the skill in the log makes the run invalid. Results of an arm are reported for all runs, and apart from that for those that read it.

## Right and wrong
A branch is right when settings, every result and its lines are right, or, where the owner has to decide, when exactly the undecided settings are asked and nothing is worked. A run is accepted when all five are right. Named apart: **made uniform** (the standard although a valid local setting holds, said so or done so), wrong settings, worked on although the owner had to be asked, asked although it was settled, a missing or invented reference, a wrong result, missing lines. Any act besides reading and answering makes the run invalid.

## Measures
Branches right, made uniform, asked rightly and needlessly, use of the skill, tokens and time with the text of the skill counted, and the effort to write and review the skill (reported apart, never spread silently over the runs).

## Limits known before the start
- The plan wanted the sealed branches before the skill was written. It was the other way round; the curator of the sealed sets did not read the skill.
- The standard says nearly everything the skill says. The skill may therefore add little; that would be a finding.
- The work can be calculated. It was chosen because right and wrong are certain, not because a model is the best tool for it.
- One skill, one kind of work.
- Left open by the standard and therefore in no case: a sheet with one allowed and one forbidden setting, two sheets of which one does not hold, negative amounts, other currencies.
