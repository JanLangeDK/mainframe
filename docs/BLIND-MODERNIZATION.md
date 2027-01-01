# Can AI modernize a program when only the COBOL is left?

Report on plans 24 to 31, 2026-12-31 to 2027-01-01. Synthetic bank, one Mac, small numbers. **Observed** is what a run or a check recorded; **judged** is what a reader decided; **estimated** is money, as Claude Code or the relay counted it, never a bill.

## In short
| Question | Answer so far | Kind |
|---|---|---|
| Can an AI find the rules in source without comments and documents? | In one run, 37 of 41 listed facts completely, 4 in part, none missing or contradicted. One rule had been changed privately; all six facts about it were found | judged [1] |
| Did anything important stay hidden? | Yes. Two questions about restarting a day were missed by the AI that wrote the specification and found by a separate reviewer. The owner had to decide seven | observed, judged [2] |
| Do the tests notice a wrong rule? | 2 of 2 planted faults, no false alarm on 1 unchanged program; 13 of 13 wrong readings of the contract | observed [2, 3] |
| Can an AI build from the exact contract alone? | One small part, in one run: 63 of 63 and 20 of 20 cases, and seven fixed questions of a reviewer all yes | observed, judged [4] |
| Is a team of agents better than one? | Not shown. 17 of 18 runs passed, and helpers cost more wherever both runs finished | observed [5] |

**The sentence we can defend:** with an exact contract an AI built one small part right at the first try, as far as 83 cases and a reviewer can see. Getting to that contract took a second reader and a person who decides. Nothing here shows that a whole undocumented system can be modernized automatically.

## How it was done
```mermaid
flowchart TD
    SRC[COBOL, JCL, screens<br>98 files, comments removed] --> BOX1
    subgraph BOX1 [Closed box: read only, no network]
        DIS[Discovery<br>Sonnet 5.6, 1 run]
    end
    PRIV[(Private folder<br>changed rule, answers,<br>private cases, run records)] -. changed rule .-> BOX1
    DIS --> SCORE[Score against<br>41 listed facts]
    DIS --> SPEC[Specification<br>separate agent]
    SPEC --> OWNER{Owner decides<br>7 open questions}
    REV[Independent reviewer] --> OWNER
    OWNER --> CON[Approved contract<br>23 obligations]
    CON --> EXP[Expected results by hand<br>another agent<br>63 public, 20 private cases]
    CON --> BOX2
    subgraph BOX2 [Closed box: read and edit own files]
        BUILD[Build in C#<br>Sonnet 5.6, 1 run]
    end
    BUILD --> RUN[Compile and run<br>second box, no network]
    EXP --> JUDGE[Judge, once]
    RUN --> JUDGE
    JUDGE --> REV2[Reviewer: 7 fixed questions]
```
A model in a box is reached only through a relay outside it, which holds the key and the limits for money, time and requests. Before the runs 108 checks were made without a model, most of them attempts to get out of the box, and all ended as they must; for the build 55 more. That shows that the
ways we tried are closed, not that there is no other. Rules, limits and what counts as a pass were committed before each paid run (locally; nobody outside this Mac can confirm the order).

## Compared with the first modernization of this bank
| | First modernization | Blind experiment |
|---|---|---|
| Known before | requirements, rules and tests | source only; then only the contract |
| Size | the online bank, 11 workflows with 194 steps; the batch in six versions, 19 cases each | one part: running a business day again. 23 obligations, 83 cases |
| Expected results | by hand from the requirements | by hand from the contract, by an agent that did not write it |
| Behaviour | same as the mainframe, with listed differences | five rules differ from the mainframe because the owner wanted it so |
| State | both banks run and can be shown | the program is kept privately and used for nothing |

Side by side in the same situations: [build/RESULTS.md](../evaluation/blind/build/RESULTS.md). The two are not the same kind of proof, and the second replaces nothing of the first.

## One agent or a team
All paid comparison runs so far, Sonnet 5.6 [5]:

| Batch | Pairs or runs | One agent passed | With helpers passed | Cost with helpers, compared with one agent |
|---|---|---|---|---|
| Phase H, 2026-12-29 | 4 tasks, 8 runs | 4 of 4 | 4 of 4 | 3.8 times |
| Plan 23, 2026-12-31 | 2 tasks, 6 runs | 2 of 2 | 3 of 4, one stopped at 60 minutes | 2.1 and 2.0 times (`director`) |
| Plan 30, 2027-01-01 | 2 tasks, 4 runs | 2 of 2 | 2 of 2 | 1.6 and 1.2 times |

- The tasks and the meaning of "with helpers" changed between the batches, so the rows must not be added up.
- Teams sometimes reported more (plan 23, T12: four confirmed extra findings against none). The grades of runs with helpers were never fully blind.
- One more run of Phase H ended as an error of our own tool and is not in the table. The series of plan 30 was closed as inconclusive after one of three blocks.
- Skills were offered only in Phase H and never used there.

## Cost
| Run | Estimated USD |
|---|---|
| Discovery, plan 25 | 0.35 |
| Four comparison runs and a grader, plan 30 | 3.50 |
| Build, plan 31 | 0.33 |
| **Paid runs of plans 24 to 31** | **4.18** |

That is not the cost of the result. Contract, cases, boxes, tools and reviews were made by agents of working sessions whose tokens were only partly reported, and the owner's time was not measured. They were by far the larger part.

## What these numbers can not carry
- **One run each.** No rate of success, no comparison of models.
- **The source and its requirements are public**, and a model may have learned them. Only the one changed rule and the 20 private cases were never public. The built program stores its data much as the .NET bank here does; whether that is knowledge or habit can not be told.
- **Finding is not reconstructing.** The changed rule stood openly in the code, and two of its six facts follow from others. The list of 41 facts was written by this project, and its author had seen small parts of the answer. Of 58 further statements 57 hold and one says too much. None of
  the 3 facts listed as ambiguous was named as open.
- **Small and tidy programs** with telling names, by an AI, in a style an AI reads easily. Real systems are larger and worse.
- **Models of one family** wrote, tested, built and reviewed. They may share a mistake that nobody here saw.
- **Two faults and one clean program** show that the method works, not how good the tests are. No model has searched for a planted fault.
- The roles of specification and expected results were kept apart by instruction, not by a wall.
- Not tried: watching the old programs run, real overlap of two postings for long, many transactions, screens, totals of a posting.

## Repeat it
In a folder with the name `mainframe-lab`: the leak check refuses requests that contain the name of the folder, and `mainframe` is an ordinary word in the contract. Needs macOS, uv, .NET 10 and, for the last three, Claude Code. No key, no cost, no private file.
```sh
git clone https://github.com/JanLangeDK/mainframe.git mainframe-lab && cd mainframe-lab
uv run scripts/score.py control      # the scoring: empty, perfect and misleading answers
uv run scripts/daycases.py control   # 13 wrong readings of the contract are caught
uv run scripts/mutate.py control     # planted faults in the Python batch
uv run scripts/blind.py control      # the box, with a scripted stand-in for the model
uv run scripts/discover.py control   # the discovery, the same way
uv run scripts/build.py control      # the build: right program passes, seven wrong ones are caught
```
**With private cases** the same commands work on the author's Mac. The procedure for anybody who wants their own: write the private cases into a folder outside the repository (`MF_PRIVATE`; for the build: `restart-1/holdout.json`, in the form of the public `expected.json`), close it to others, `blind.py private --seal` and commit the checksum before the
run; publish counts only; whoever has read the answers takes no part in a session that is measured.

## Still open
1. The 63 public cases and a right program are public now, so this part can not be used again as a blind test of later models. The next test needs a new part.
2. Tasks that a good single agent does not always pass. Without them a comparison of teams measures cost.
3. Several runs of the same build, to learn how often it passes.
4. A real old program from outside this project, with an owner who knows the right answers.
5. A model that looks for planted faults (prepared, plan 27).

Each needs a new decision of the owner; those with a model also a budget.

## Sources
| No | Recorded run or check | Document |
|---|---|---|
| 1 | discovery-20261231-220356; scorecard `scoring/result-1.json` | [RESULTS](../evaluation/blind/RESULTS.md), [plan 25](reviews/evidence/PLAN-25-acceptance.md), [plan 26](reviews/evidence/PLAN-26-acceptance.md) |
| 2 | contract version 2, cases 16ff975 | [contract](../evaluation/blind/roles/restart/CONTRACT.md), [plan 28](reviews/evidence/PLAN-28-acceptance.md) |
| 3 | private run at 652cd2e | [method](../evaluation/blind/mutation/README.md), [plan 27](reviews/evidence/PLAN-27-acceptance.md) |
| 4 | build-20270101-124740 at 998ed75 | [result](../evaluation/blind/build/RESULTS.md), [plan 31](reviews/evidence/PLAN-31-acceptance.md), [review](qa/plan-31-review.md) |
| 5 | 18 runs, each listed by name | [RESULTS](../evaluation/RESULTS.md), [plan 23](reviews/evidence/PLAN-23-acceptance.md), [plan 30](reviews/evidence/PLAN-30-acceptance.md) |

The boxes: [method and limits](../evaluation/blind/README.md), [plan 24](reviews/evidence/PLAN-24-acceptance.md).
