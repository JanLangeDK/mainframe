# Changing the way of working, or only adding AI to it? State of the research

Phase P, plans 33 to 40, 2027-01-02. **The instruments exist. The questions are not answered: plan 33 was stopped after one block and two tries of harder tasks (eight runs, no difference shown, [results](../evaluation/process/RESULTS.md)); nothing was measured in the other seven plans, and nobody did a task by hand for comparison.** Everything below is about synthetic cases of a fictional bank.

## What was asked, and what is known
| Plan | Question | What exists and was checked | Known about the question itself |
|---|---|---|---|
| [33](../evaluation/process/PROTOCOL.md) | Is a process built around AI better than AI inside the old process? | two ways of working, the same task, answers of the owner and judge for both; a runner | stopped: no difference shown in four pairs, the full comparison was not run |
| [34](../evaluation/process/decisions/PROTOCOL.md) | Can an agent bring people only the decisions that are theirs? | decision packets, a score against a fixed key, a gate for what is undecided | nothing measured |
| [35](../evaluation/process/knowledge/PROTOCOL.md) | Can it tell facts, exceptions, defects, contradictions and gaps apart? | register with sources and owners, score by kind of error | nothing measured |
| [36](../evaluation/process/autonomy/PROTOCOL.md) | Can an agent earn and lose the right to act? | gate outside the model: list, limits, approvals for one request, budget, levels, stop | nothing measured |
| [37](../evaluation/process/month/PROTOCOL.md) | Does work that remembers survive interruptions better? | a simulated month, interrupted at every step | nothing measured about an agent; for the scripted worker, see below |
| [38](../evaluation/process/skills/PROTOCOL.md) | Does one shared skill help branches that differ? | a versioned skill, five kinds of branch, use read from a log | nothing measured |
| [39](../evaluation/process/economics/PROTOCOL.md) | What does a way of working cost as a whole? | calculation in which unknown stays unknown | a known part only, below |
| [40](../evaluation/process/improvement/PROTOCOL.md) | Can a way of working learn without grading itself? | one cycle with fresh proof, another judge, the owner and a way back | nothing measured |

## Figures, and what kind they are
| Figure | Kind | Scope | Source |
|---|---|---|---|
| Ten earlier programming runs: alone 4 of 4 right, known part of the cost 2.73 USD; with a helper 4 of 4, 4.58 USD; with helper and tester 1 of 2, 1.24 USD and one unknown | recorded; cost estimated by the client, for plan 30 with a share of the grading, for plan 23 without (not published) | two tasks, each in two versions that are not comparable with each other; one model; plans 23 and 30 | `economics.py report measured`; [RESULTS](../evaluation/RESULTS.md) |
| The same runs: time of people, preparation, discovery, infrastructure | **unavailable** | never recorded | same |
| A month of 8 tasks ends as expected after an interruption at each of its 20 steps, with saved state | simulated | one stream, scripted workers | `month.py control` |
| Without saved state: after none of the 20 | simulated, **true by construction**: the script loses its state | same | same |
| Second authors agree with the keys of plans 33 to 35 | judged | sealed: 40 of 40 results, 24 of 24 roles and answers, 24 of 24 values and statuses (not the cited lines); authors are models of one family | `process.py`, `decisions.py`, `knowledge.py` with `private` (only on the Mac with the private folder) |
| Paid model runs in phase P: 8, 1.31 USD. Both ways of working level in all four pairs (14 of 14 twice, 19 of 22, 13 of 22); the one built around AI cheaper in each, as its fewer sessions suggest | measured; the last two pairs are tries of the difficulty and no result by the protocol | one model, three tasks, one run per cell | evaluation/process/RESULTS.md |
| Tokens of the working session | **unavailable** | | |

No figure compares AI with people. No figure is a saving.

## What building the instruments taught
These are observations from the work, each from one case. They are not results about the questions.
1. **A score is only as good as the mistakes its author thought of.** Several first versions passed their own controls and were deceived afterwards: citing every document counted as proof (34); an agent could write itself in as the owner (35); a second refund went through under a new key (36); a step lost to an interruption cost no time, and a control expected exactly that (37); somebody who had seen the test cases could propose the change (40). Found by reviewers: docs/qa/.
2. **Evidence has to reach the gate without the agent.** An approval bound to a document is worth nothing if the agent chooses which copy of the document the gate sees; the first draft of plan 37 had that gap.
3. **Offered, claimed and used are three things.** What an answer says about its own working must not be counted.
4. **A hypothesis can be true by construction.** That happened in plan 34 (one arm asks everything), in 35 (one arm gets more sources) and in 37 (one arm forgets). It is written in the protocols, because a later result would otherwise look like a finding.
5. **Rules that seem complete are not.** A curator who had to derive results from the one-page standard of plan 38 listed thirteen places where it was open or easy to misread (docs/qa/plan-38-review.md).
6. **Most categories of cost were never recorded.** In the ten recorded runs only the cost of the model and the elapsed time are known. A comparison of ways of working that records only the model would repeat that.

## Ways this could fail in a trial
- Every finished run passes, as in plans 23 and 30: then only cost is measured.
- The model knows this public repository.
- Author, second author, curator, reviewer and worker are models of one family and may share their mistakes.
- Few cases: one pilot block shows that the method works, not which way is better.
- The conventional arm of plan 33 may be a poor picture of a real conventional process.

## What could be tried elsewhere
Hypotheses, not recommendations: bind approvals to request *and* evidence; let agents lose a level by themselves and gain one only from a person; keep unknown costs visible; separate who proposes a change from who judges it; write down where a shared standard ends and a local decision begins. Whether any of it holds in a real organisation is not known from here.

## Open, each needs the owner's approval
| Trial | State |
|---|---|
| A step that only lists wordings with two readings, in either way of working | idea from plan 33: both ways missed the same points that seem settled; no protocol yet |
| Plans 34, 35, 38 | sealed cases exist; runner and instructions missing |
| Plans 36, 37, 40 | sealed cases and runner missing; 36 also needs the policy approved |
| Plan 39 | follows the others |
| One task done and timed by a person | would be the only human baseline |

**Recommended order:** nothing at once. If one of these is wanted, first ask whether the ways compared can come out differently at all; plan 33 learned that late.

## Repeat it without a model, a mainframe or any cost
```
for s in process decisions knowledge autonomy month skills economics improvement; do uv run scripts/$s.py control; done
uv run scripts/process.py rehearse
```
The `private` commands need sealed cases that are not published.
