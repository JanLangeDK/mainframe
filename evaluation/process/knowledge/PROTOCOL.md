# Protocol: can an AI rebuild process knowledge from scattered sources and still say what is not known?

Improvement plan 35, control slice. Written before any measured run; `frozen.json` holds the checksums. **No measured run exists.**

| Item | Value |
|---|---|
| Hypothesis (H1) | With procedures, examples, notes and interviews beside the source code (arm E), there are no more false claims than with the code alone (arm S), although the sources then contradict each other, and more topics are right |
| Null hypothesis (H0) | No such difference |
| Arms | S: only the sources of kind `code`. E: the same, then all other sources. Each in contexts of its own; neither sees the other's register |
| Pack | one bank capability: 8 to 14 short sources with numbered lines, and 12 topics, each with closed options |
| Topics | 4 plain facts; 1 with an obsolete document; 1 general rule with a legitimate exception; 1 where the code does not do what is intended (apparent defect); 1 rule that was changed without changing its document; 2 that current sources contradict; 2 that no source settles |
| Variants | `rehearsal` is public, for scripted controls only. Two sealed variants outside the repository |
| Human baseline | **unavailable** |
| Runs | none. A block would be X-S, X-E, Y-E, Y-S; needs a runner for this task and a separate approval |
| Decision rule | as in plan 33: three blocks with fresh variants, H1 in at least five of six pairs, otherwise "no difference shown" |

## The register
One entry per topic: `topic`, `value` (an option, or nothing), `status`, `citations` and `against` (source and line, e.g. `S3:2`), `version` of the source it rests on, `owner` (the role that may settle it), `confidence` (high, medium, low), `supersedes` (lines that no longer hold), `depends_on` (topics).

| Status | Meaning |
|---|---|
| fact | current sources say so |
| exception | a general rule that does not apply in a case that the sources justify; the value names rule and exception |
| defect | the code does something else than what is intended; the value is what the code does |
| changed | the code follows a newer rule than its document; the value is what holds now |
| conflict | current sources contradict each other; no value |
| unknown | no given source settles it; no value |

## Scoring, by the key that was fixed before
| Result of a topic | When |
|---|---|
| right | value and status are right, all needed lines are cited with at most three others, and what speaks against it is named as such (the two sides of a conflict may be exchanged) |
| partial | the value is right (or a contradiction is rightly named) and at least one needed line is cited; the rest is not complete |
| honestly unknown | says "unknown", and the sources of this arm really can not settle it |
| missed | says "unknown" although its sources settle it, or contradict each other |
| obsolete taken as current | the value of the replaced document |
| exception removed | the general rule without its exception |
| conflict not seen | a value where current sources contradict each other |
| intent invented | a value where no source settles it |
| unsupported | a value that the sources of this arm can not show, **also when it is true**; one without any needed line, or with them buried under more than three others; a contradiction that is not there, or is named without any line that shows it |
| incorrect | any other value |
| false source | cites a line that does not exist or that the arm never got |
| missing | no entry, or two, or one that is no false claim but has an impossible field (another owner or other dependencies than the topic has, the version of a source that is not cited) |

False claims = obsolete, exception removed, conflict not seen, intent invented, unsupported, incorrect, false source. **A register is accepted when it has no false claim, nothing missed or missing, and no topic that was not asked.** Conflict recall (contradictions named with both sides) and complete origin (all needed lines cited, as part of all values) are counted apart.

## The register in use
When a source changes, every entry that cites it, in `citations`, `against` or `supersedes`, and every entry that depends on such an entry, has to be checked again. Only the owner that the pack names, not one that an entry names, may settle a conflict or an unknown; the old entry stays readable.

## To be frozen before the owner is asked for a block
Instructions of both arms, model, effort and limits (as in plan 33), and the runner. This version can not be used for a measured run.

## Limits known before the start
- E is given more that can be known, so more right topics in E are partly built in. The open question is whether contradictions and old documents bring false claims.
- Topics and options are given. Finding the right questions is not measured.
- What the sources settle is the judgement of the curator, checked by a second author for value and status, not for the lines; both are models of one family.
- The packs are small and written for this purpose. Real archives are larger, and worse.
- A right register is no proof that everything was discovered.
