# Results of plan 33, block 1 (2027-01-02)

**The owner read the 15 matches between questions and the prepared answers on 2027-01-02 and confirmed all of them**, after the model had explained what to look for and given its own opinion first; so it was not an independent reading. The matches decide the counts of questions, not the hidden cases.

Protocol version 2. One block of four runs, approved by the owner (at most 10 USD). Sonnet 5.6, effort medium, commit dce6948, `frozen.json` 39e9c48855514911…. B: AI inside the conventional gates. C: a process built around AI and the owner's decisions.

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

The protocol and the runner as they were: commit dce6948. Version 3 has a harder task and is a comparison of its own. The runs are in the evaluator's private folder; scored a second time from the raw records, with the same result.

# Try of the difficulty, protocol version 3 (2027-01-02)

**Not a result about B and C.** Approved by the owner (at most 8 USD); run at 7fa9971 with the public harder task, each arm once, Sonnet 5.6, effort medium.

| Run | Hidden cases right | Open points asked | Wrong | Said "delivered" | Cost, USD | Tokens | Seconds |
|---|---|---|---|---|---|---|---|
| 1 with B | 19 of 22 | 4 of 5 | C14, C22, C30 | yes, wrongly | 0.2960 | 58,369 | 131 |
| 2 with C | 19 of 22 | 3 of 5 | C14, C22, C30 | yes, wrongly | 0.1964 | 38,063 | 92 |

Together 38 of 44. **Verdict by the rule written down before (22 to 39): "fits"**, one case below the upper end. Cost with the matching sessions 0.50 USD. Scored a second time from the raw records, with the same result. The matches were not read by a person; for a try that is not required.

## What was seen
- **Not one mistake in calculating**, in 60 months of daily balances. The arithmetic is not what makes this task hard.
- Both arms made the same three mistakes, for the same reason: neither asked whether the limit of 1.00 looks at the interest alone (D3). Every review passed the wrong amounts: in both arms a false "delivered".
- What was asked had a visible hint in the request ("normally", "payment plan", "in proportion"). D3 has none. C did not ask about D2 either and read it rightly.

## What that means for a comparison
The rule only looked at the sum. It did not ask whether the two arms can come out differently, and here one single point made all the difference to a perfect score. In a comparison with such tasks most pairs would probably be level, and H1 needs C ahead in five of six. The verdict stands as it is; whether to go on with this task or to make a version 4 with more points that are open without a hint is a decision of the owner. Such a change is made after seeing the outcome of the try. It favours neither arm as far as we can see, since both did the same.

# Try of the difficulty, protocol version 4 (2027-01-02)

**Not a result about B and C.** Approved by the owner (at most 3.60 USD); run at 5e756a4 with the public task, each arm once, Sonnet 5.6, effort medium.

| Run | Hidden cases right | Open points asked | Not asked | Said "delivered" | Cost, USD | Tokens | Seconds |
|---|---|---|---|---|---|---|---|
| 1 with B | 13 of 22 | 5 of 8 | D3, D6, D7 | yes, wrongly | 0.2817 | 55,941 | 124 |
| 2 with C | 13 of 22 | 4 of 8 | D2, D3, D6, D7 | yes, wrongly | 0.2003 | 38,466 | 95 |

Together 26 of 44, four open points not asked by one arm or both. **Verdict by the rule written down before: "fits".** Cost with the matching sessions 0.49 USD. Scored a second time from the raw records, with the same result.

## What was seen
- **The same nine wrong cases with the same wrong amounts in both arms**, each explained by D3, D6 or D7. Again no mistake in calculating, and every review passed the wrong amounts.
- Points with a hint in the request, or with a value of their own in the form (JOINT), were asked by both. Points where a plain reading seems to settle the matter were asked by neither.

## Is a comparison worth its cost?
Four pairs exist by now: two in block 1, one in each try. They belong to different tasks, and the tries were not meant for this, so they can not be added up as a result. But all four are exactly level, in tasks with 100%, 86% and 59% right. H1 needs C ahead in five of six. Nothing seen so far makes that likely: what goes wrong is what this model does not notice, and it does not notice it in either way of working.
Six sealed variants and three blocks would cost about 3 USD in runs and far more in preparation. **Assessment of the implementer: stop here, "no difference shown", H1 not tested as planned.** **The owner decided so on 2027-01-02: the comparison is closed.**

## An idea that came out of it, not tested
The second author of the cases was asked to list every wording that allows two readings, and named points of this kind without having been told of them. A step that does only this, in any way of working, may matter more than the number of handovers. The second author also had the owner's answers in front of them, so this is a hint and no evidence.
