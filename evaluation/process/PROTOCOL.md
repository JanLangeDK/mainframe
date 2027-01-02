# Protocol: does a process redesigned around AI deliver better than AI added to the old one?

Improvement plan 33, first control slice. Written before any measured run. `frozen.json` holds the checksums of this file, the treatments, the rehearsal task and the scorer; `process.py control` fails when one of them changes. **No measured run exists. Nothing here says that either way of working is better.**

| Item | Value |
|---|---|
| Hypothesis (H1) | With the same task, model, limits and owner answers, arm C has a larger share of correct hidden cases than arm B, or the same share with fewer tokens |
| Null hypothesis (H0) | No such difference. This is assumed until fresh repetitions say otherwise |
| Arms | `treatments.json`. A: conventional, people. B: the same gates, AI does the work. C: outcome, discovery, owner decisions, implementation, independent acceptance |
| Human baseline (A) | **Unavailable.** Nobody has done the task under these conditions. An AI that follows the conventional steps is arm B, never A |
| Task family | One small change request for a synthetic bank: a charge or credit decided per account. Four rules stated, three points left open, 20 cases |
| Variants | `rehearsal` is public and used for scripted controls only, never for a measurement. Two sealed variants for measurement are outside the repository |
| One block | four runs, each variant once with each arm, each in a new context: X with B, X with C, Y with C, Y with B. A second block starts with Y and C |
| Model, limits | the same for both arms, set when the owner approves a block. Proposal in README.md; nothing is approved |

## What both arms get
The request, the form of input and output, and six example cases that show stated rules only. The open points are not marked. An arm may ask the owner. The owner's answers are written beforehand and are the same for both; a question is answered only if it was asked. A question outside the sheet gets "not decided: follow the request". Who matches a free question to the sheet does not know the arm's result.

## Same definition of done for every arm
1. The answers to all 20 cases are right, the 14 hidden ones too. One oracle, the same for all arms.
2. The event record is complete: every handover of the arm once, every question answered once, accepted by a role that did not implement.
3. It ended by itself within the limits.

## Measures
| Measure | Kind | Rule |
|---|---|---|
| Hidden cases right (main) | measured | n of 14 |
| Stated rules broken, open points guessed wrongly | measured | by the rule ids of the failed cases |
| Open points asked, guessed, needless questions | measured | counts against the owner's sheet |
| Tokens, cost | as reported by the client | otherwise "unavailable" |
| Cycle time, waiting time | measured with a real clock only | a scripted clock gives "simulated"; such times are never compared |
| Active minutes of a person | measured only if a person was timed | otherwise "unavailable". Prepared answers cost no minutes and say nothing about them |
| Rework | measured | returns after a failed review |
| Handovers | part of the treatment | reported, but fewer handovers in C is how C is built, not a result |

## What counts as what
| Case | Treatment |
|---|---|
| Stopped by time or budget | failure, stays in the count |
| "Delivered" although the oracle says no | failure, reported as false completion |
| Handover missing or double, answer without question, acceptance by the implementer | the run is not accepted, whatever the answers |
| Login, service or harness error | invalid, reported apart, its cost counts |
| Any of these | no repeat and no substitute in the same block |

## Stopping, and what may be said
A block ends early when its approved money or time would be exceeded, when an arm leaves its box, or when a sealed file was seen. One block shows whether the experiment can be run, nothing more. A statement about B and C needs at least three blocks with fresh variants; then counts and differences per variant, no "better in general". Never: savings, productivity of people, other organisations.

## Known weaknesses before the start
- The tasks are small. A good model may get everything right in both arms; then only tokens can differ.
- Request, answers, tools and cases come from models of one family.
- The public rehearsal shows the shape of the task. A model with access to the repository would know that three points are open; the box must prevent that.
- Arm B is our description of a conventional process, not that of a real organisation.
