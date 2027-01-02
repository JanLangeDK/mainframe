# Changing the way of working, or only adding AI to it? State of the research

Phase P, plans 33 to 40, 2027-01-02. **The instruments exist. The questions are not answered: no model has been measured in any of the eight plans, and nobody did a task by hand for comparison.** Everything below is about synthetic cases of a fictional bank.

## What was asked, and what is known
| Plan | Question | What exists and was checked | Known about the question itself |
|---|---|---|---|
| [33](../evaluation/process/PROTOCOL.md) | Is a process built around AI better than AI inside the old process? | two ways of working, the same task, answers of the owner and judge for both; a runner that was rehearsed with a script | nothing measured |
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
| Ten earlier programming runs: alone 4 of 4 right, known part of the cost 2.73 USD; with a helper 4 of 4, 4.58 USD; with helper and tester 1 of 2, 1.24 USD and one unknown | recorded; cost estimated by the client | two tasks, each in two versions that are not comparable with each other; one model; plans 23 and 30 | `economics.py report measured`; [RESULTS](../evaluation/RESULTS.md) |
| The same runs: time of people, preparation, discovery, infrastructure | **unavailable** | never recorded | same |
| A month of 8 tasks ends as expected after an interruption at each of its 20 steps, with saved state | simulated | one stream, scripted workers | `month.py control` |
| Without saved state: after none of the 20 | simulated, **true by construction**: the script loses its state | same | same |
| Second authors agree with the keys of plans 33 to 35 | judged | sealed: 40 of 40, 24 of 24, 24 of 24; authors are models of one family | `process.py`, `decisions.py`, `knowledge.py` with `private` (only on the Mac with the private folder) |
| Paid model runs in phase P | recorded | 0 runs, 0 USD | acceptance records |
| Tokens of the working session | **unavailable** | | |

No figure compares AI with people. No figure is a saving.

## What building the instruments taught
These are observations from the work, each from one case. They are not results about the questions.
1. **A score is only as good as the mistakes its author thought of.** Every first version passed its own controls and was then deceived by a reviewer or a mutant: citing every document counted as proof; the worker could hand the gate an outdated copy of a document; a second refund went through under a new key; an audit of the end state did not see work done in the wrong order; somebody who had seen the test cases could propose the change.
2. **Evidence has to reach the gate without the agent.** An approval bound to a document is worth nothing if the agent chooses which copy of the document the gate sees.
3. **Offered, claimed and used are three things.** What an answer says about its own working must not be counted.
4. **A hypothesis can be true by construction.** That happened in plan 34 (one arm asks everything), in 35 (one arm gets more sources) and in 37 (one arm forgets). It is written in the protocols, because a later result would otherwise look like a finding.
5. **Rules that seem complete are not.** A curator who had to derive results from the one-page standard of plan 38 listed thirteen places where it was open.
6. **Most of the known cost is missing.** In the ten recorded runs, everything but the model is unknown. A comparison of ways of working that records only the model would repeat that.

## Ways this could fail in a trial
- All tasks are passed by both arms, as in plans 23 and 30: then only cost is measured.
- The model knows this public repository.
- Author, second author, curator, reviewer and worker are models of one family and may share their mistakes.
- Few cases: one pilot block shows that the method works, not which way is better.
- The conventional arm of plan 33 may be a poor picture of a real conventional process.

## What could be tried elsewhere
Hypotheses, not recommendations: bind approvals to request *and* evidence; let agents lose a level by themselves and gain one only from a person; keep unknown costs visible; separate who proposes a change from who judges it; write down where a shared standard ends and a local decision begins. Whether any of it holds in a real organisation is not known from here.

## Open, each needs the owner's approval
| Trial | State |
|---|---|
| Plan 33, one block: 4 runs, at most 2.50 USD each, 10 USD together | runner rehearsed; can be approved |
| Plans 34, 35, 38 | sealed cases exist; runner and instructions missing |
| Plans 36, 37, 40 | sealed cases and runner missing; 36 also needs the policy approved |
| Plan 39 | follows the others |
| One task done and timed by a person | would be the only human baseline |

**Recommended order:** plan 33 first. If both arms pass everything, as in the earlier trials, make the task harder before spending on the others.

## Repeat it without a model, a mainframe or any cost
```
for s in process decisions knowledge autonomy month skills economics improvement; do uv run scripts/$s.py control; done
uv run scripts/process.py rehearse
```
The `private` commands need sealed cases that are not published.
