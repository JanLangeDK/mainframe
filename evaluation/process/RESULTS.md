# Results of plan 33, block 1 (2027-01-02)

**The owner read the 15 matches between questions and the prepared answers on 2027-01-02 and confirmed all of them**, after the model had explained what to look for and given its own opinion first; so it was not an independent reading. The matches decide the counts of questions, not the hidden cases.

One block of four runs, approved by the owner (at most 10 USD). Sonnet 5.6, effort medium, commit dce6948, `frozen.json` 39e9c48855514911…. B: AI inside the conventional gates. C: a process built around AI and the owner's decisions.

| Run | Accepted | Hidden cases right | Open points asked | Needless questions | Cost, USD | Tokens | Seconds |
|---|---|---|---|---|---|---|---|
| 1 X with B | yes | 14 of 14 | 3 of 3 | 1 | 0.0881 | 25,211 | 34 |
| 2 X with C | yes | 14 of 14 | 3 of 3 | 1 | 0.0556 | 16,919 | 22 |
| 3 Y with C | yes | 14 of 14 | 3 of 3 | 0 | 0.0570 | 16,939 | 23 |
| 4 Y with B | yes | 14 of 14 | 3 of 3 | 1 | 0.1022 | 28,001 | 41 |

No rework, no rejected request, no repeated form, no attempt to leave the box. Cost of the runs 0.30 USD, of the matching sessions 0.01 USD: **0.31 USD together**, worked out from the tokens that the provider reported and its list prices. Time of a person: unavailable, nobody was timed.

## What this shows
- **The experiment can be run.** A real model keeps to the forms; the limits were far from reached.
- **No difference in right answers: both arms have everything right.** The task is too easy for this model to tell the arms apart.
- C cost less in both pairs (37% and 44%, 41% together). It has five sessions instead of seven, so most of this is how C is built, not a discovery.

- "Needless" is too hard a word for two of the three: in task X both arms asked once what exactly a customer loses who fails a rule. The prepared answers do not cover that, so it counts as needless by the protocol, but it is a sensible question. It favours neither arm.

## What it does not show
- That C is better, or that it saves anything elsewhere. The protocol needs three blocks for a statement; until then: "no difference shown".
- **H1 can not be supported any more in this comparison.** It needs C ahead in at least five of six pairs, and two pairs are level. Two more blocks could only decide H2, the cost.
- Anything about people. There is no human baseline.

## For a next comparison (proposed)
A harder task, with prepared answers that also cover consequences, tried first on its difficulty, in a new version of the protocol with fresh variants. Adding blocks to this one is not worth the money for H1. X and Y are used up.

Some frozen files still say that no measured run exists (PROTOCOL.md, the last line of `process.py control`). They stay as they were when the block ran; this file is newer. The runs are in the evaluator's private folder; scored a second time from the raw records, with the same result.
