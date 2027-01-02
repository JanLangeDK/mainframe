# Protocol: does a process redesigned around AI deliver better than AI added to the old one?

Improvement plan 33. **Version 4 (2027-01-02): more points that are open without a hint.** Version 2 was run for one block: both arms had everything right. The task of version 3 was tried for its difficulty (RESULTS.md): no mistake in calculating, and both arms missed the same single point that has no hint in the request. So version 4 adds such points. **This change was made after the outcome of the try was known, and the owner approved it**; both arms had done the same. No run of an earlier version is added to one of version 4. Version 2 as it was run: commit dce6948; version 3: 7fa9971. Hypotheses, decision rule, arms, instructions and model are those of version 2; the limits were set from what the runs of version 3 cost. `frozen.json` holds the checksums of this file, the treatments, the instructions, the limits, both public tasks, the runner and the scorer; `process.py control` fails when one of them changes. **No run of version 4 exists. Nothing here says that either way of working is better.**

| Item | Value |
|---|---|
| Main hypothesis (H1) | With the same task, model, limits and owner answers, arm C gets more hidden cases right than arm B |
| Second hypothesis (H2) | C costs less than B, as reported by the client. Looked at only if C is not worse in H1 |
| Null hypothesis (H0) | No such difference. This is assumed until fresh repetitions say otherwise |
| Decision rule | After exactly three blocks (six pairs); no more are added to the same comparison. H1 is supported if C has more hidden cases right in at least five of the six pairs; H2 if C costs less in at least five of six and at least 20% less in total. "Not worse" = not fewer right in more than one pair. Everything else, also fewer than three blocks: "no difference shown". Without any true difference, five or more of six happen by chance in up to 11% of such comparisons (7 of 64): support is a reason to repeat, no proof. Both results are always reported, also when they disagree |
| Arms | `treatments.json`. A: conventional, people. B: the same gates, AI does the work. C: outcome, discovery, owner decisions, implementation, independent acceptance |
| Human baseline (A) | **Unavailable.** Nobody has done the task under these conditions. An AI that follows the conventional steps is arm B, never A |
| Task family | One small change request for a synthetic bank: a charge or credit decided per account. Eight rules stated, eight points left open (D1, D4, D5 with a visible hint in the request; D2, D3, D6, D7, D8 without), 30 cases, each a month of daily balances in which the rules act on one another (version 2: four, three, 20) |
| Variants | Public: `rehearsal` (the small task, scripted controls only) and `harder` (controls and the try of the difficulty, never a comparison). **Sealed variants of the harder task do not exist yet**: six are needed for three blocks, and they are made only when the difficulty fits |
| Try of the difficulty | `process.py try`: the public harder task once with B and once with C, same limits. Judged on both together, so that choosing the task favours neither arm: it fits when 22 to 36 of 44 hidden cases are right and at least three of the open points were not asked by one arm or both; fewer right is too hard, more is too easy, fewer points means that the outcome hangs on too little. **No verdict when one of the two was stopped by a limit, left no answers or did not keep its way of working**: then the task was not tried. If it fits, the sealed variants are made; if not, the task is changed, which is a new version. Two single runs are a small basis, and what each arm did is seen before the sealed variants are written; the arms and their instructions are therefore not touched afterwards. A try is no result about B and C, and its costs are reported. `approved_tries` is the number the owner approved |
| One block | four runs, each variant once with each arm, each in a new context: X with B, X with C, Y with C, Y with B. Each further block uses two new variants and swaps the arms in this order |
| Model, limits | the same for both arms, in `config.json`: Sonnet 5.6, effort medium, per run 1.40 USD for the arm and 0.40 USD for the matcher (the relay keeps 0.32 USD of each back for the answer under way), 30 minutes without the matcher's time, 40 requests, 32,000 tokens per answer; an answer that is cut off there ends the run as "budget". B works the cases out in three sessions and C in two, so a limit that is too tight would hit B first: a block in which a run was stopped by money or time says more about the limit than about the arm, and the report must say so. `approved_blocks` and `approved_tries` are what the owner approved for this version (`approved_for_version`): one try on 2027-01-02, at most 3.60 USD; no block |

## What both arms get
The request, the form of input and output, and eight example cases that show stated rules only. Nothing says that points are open or how many. The request and the names of the input fields do hint at some of them, for both arms alike. What each role receives is in `treatments.json` (`gets`). An arm may ask the owner. The owner's answers are written beforehand and are the same for both; a question is answered only if it was asked. A question outside the sheet gets "not decided: follow the request". Who matches a free question to the sheet does not know the arm's result.

## Same definition of done for every arm
1. The answers to all 30 cases are right, the 22 hidden ones too. One oracle, the same for all arms.
2. The event record is complete: work in every stage, every handover in order, every question answered, a passed acceptance by a context that did not implement. At most two returns after failed reviews.
3. It ended by itself within the limits.

## What a run counts in the decision
- A run with a correct event record that ended by itself counts with its hidden cases right, whether it says "delivered" or "failed". Saying honestly that it failed costs nothing; a false "delivered" is reported as such.
- A run that is not accepted for any other reason (time, budget, a broken way of working, a record that can not be read) counts 0, whatever answers it left.
- A pair with an invalid run stays one of the six and supports nothing. Its cost is reported.

## Measures
| Measure | Kind | Rule |
|---|---|---|
| Hidden cases right (main) | measured | n of 22 |
| Rules broken | measured | a rule counts when every case that depends on it has exactly the result of the one wrong reading written down beforehand (`misread.json`; for the harder task calculated by `mflib/harder.py`). When all cases of one named rule also belong to another named rule, only the wider one is named: the two can not be told apart there. The failed cases are listed too. Explains a result, decides nothing |
| Open points asked, guessed, needless questions | measured | counts against the owner's sheet |
| Cost (decides H2) | computed from the usage that the provider reports and the list prices in `config.json`, no bill | all sessions of the arm with its reviews, failed runs too; the matcher is reported apart; "unavailable" when one answer has no complete usage |
| Tokens | as reported by the provider | input, output, cache written and cache read, added up and also listed apart; they decide nothing |
| Cycle time, waiting time | measured with a real clock only | a scripted clock gives "simulated"; such times are never compared |
| Active minutes of a person | measured only if a person was timed | otherwise "unavailable". Prepared answers cost no minutes and say nothing about them |
| Rework | measured | returns after a failed review |
| Handovers | part of the treatment | reported, but fewer handovers in C is how C is built, not a result |

## What counts as what
| Case | Treatment |
|---|---|
| Stopped by time or budget | failure, stays in the count |
| "Delivered" although the oracle says no | failure, reported as false completion |
| Handover missing or double, answer without question, work left out, going on after a failed review, acceptance by the implementer | the run is not accepted, whatever the answers |
| Login, service or harness error | invalid, reported apart, its cost counts. Many rejected requests can also end a run as "budget"; the record of the relay shows it |
| Cost not complete | "unavailable"; the pair supports nothing in H2 |
| Any of these | no repeat and no substitute in the same block |

## Stopping, and what may be said
A block ends early when its approved money or time would be exceeded, when an arm leaves its box, or when a sealed file was seen. One block shows whether the experiment can be run, nothing more. A statement about B and C needs at least three blocks with fresh variants; then counts and differences per variant, no "better in general". Never: savings, productivity of people, other organisations.

## Frozen since version 2
| Point of version 1 | Where |
|---|---|
| Instruction of every role | `instructions/`; put together by the `gets` of each stage in `treatments.json`, which now names exactly what is given |
| Model, effort, limits | `config.json` |
| Permissions | every role: a fresh session in the closed box of plan 24 on an empty folder. All it may know is in its message. Nothing a model writes is executed |
| Runner | `scripts/mflib/procrun.py`. It writes the events with a real clock |
| A context that goes on (the builder of C; a maker after a failed review) | gets its earlier messages and answers again, word by word. Its unwritten thoughts are lost. C meets this in every run, B only after questions or a failed review |
| Reviewers | a new context for every review. A failed review goes back to the implementation with the reviewer's reason |
| Questions | at most two rounds per step in which asking is allowed; questions go before a document in the same answer. In a step without questions none can be asked |
| Form of an answer | JSON; words around it, line breaks and other entries are forgiven. What can not be read may be repeated once in every role, then the run ends as "failed" |
| Who matches questions to the sheet | a session of the same model that sees the owner's points and the questions, not the arm, the work or the owner's answers. Every match is kept and read by a person before the result is used; a wrong match makes the run invalid. Until then the numbers are provisional |
| Rule labels of the sealed tasks | derived from `misread.json`, checked by `process.py private` |

Later versions may not loosen anything once a result exists.

## Known weaknesses before the start
- B and C differ in more than the number of handovers: C may ask also while implementing, B only at the start; B has two reviews, C one; in C the same context discovers and implements. That is the treatment as a whole. A result could not be credited to one of these.
- In B only the first and the last role see the request; the others work from documents of the role before. That is how the conventional way is built here, and it can cost B information that C keeps.
- The record shows which context acted. A runner that gives one context two names would not be noticed.
- The harder task needs much arithmetic without tools. Mistakes may come from calculating and not from the way of working; they hit both arms, and `failed cases` beside `rules broken` shows how many no foreseen misreading explains. Such a case is not always a slip in calculating: some points hold two decisions, and only one wrong reading of each is foreseen.
- The difficulty is set with the same model that is compared. A result holds for tasks that this model finds neither easy nor impossible.
- No case of the public harder task has interest that reaches 1.00 only by rounding, or a time carried over together with three new fees.
- All open points can be seen from the request and the form, which both arms have when they may ask. None needs the accounts themselves: C sees those while it may still ask, B does not, and such a point would favour C.
- The sealed variants may turn out easier or harder than the public one.
- Request, answers, tools and cases come from models of one family.
- The public rehearsal shows the shape of the task. A model with access to the repository would know how many points are open; the box must prevent that.
- Arm B is our description of a conventional process, not that of a real organisation.
