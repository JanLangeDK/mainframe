# Plan 33, first control slice: ways of working compared — 2027-01-02

| | Status |
|---|---|
| **Control slice** (protocol, treatments, event record, scorer, scripted controls, sealed tasks) | **accepted** |
| **Empirical trial** (B against C with a real model) | **not run** |
| Human baseline (A) | **unavailable**: nobody did the task under comparable conditions |

**Accepting the controls says nothing about the hypothesis.** They show that the scorer accepts and refuses the scripted runs it was given as the protocol says.

| Item | Value |
|---|---|
| Start / tested commit | 2a67724 (planning documents only on top of 8a82113) / 6a242b0. Later only documents changed |
| Approval | owner, 2027-01-02: control slice only; no paid run, no push. Nothing paid was started |
| New | `evaluation/process/`, `scripts/process.py`, `scripts/mflib/process.py`, `scripts/mflib/rehearsal.py`, `tests/unit/test_process.py`; D-053 |
| Changed | `evaluation/blind/private.json` (10 sealed files added: 15 to 25) |
| Unchanged | both banks, six batch versions, contracts, fixtures, golden masters, configuration (`git diff` of those folders is empty). No dependency, service or background program |
| Protocol | `evaluation/process/frozen.json`, seven checksums with the scorer; `process.py control` checks them |

## Plan criteria
| Criterion | Result |
|---|---|
| Right outcome passes, wrong one fails; same oracle for both arms | 75 of 75 controls (results/plan33/control.txt): per arm two right runs, 32 wrong ones each refused for its named reason |
| Missing or double handover, false completion, wrong reading | each has a control; the seven misread rules are told apart exactly |
| Fresh sealed tasks | two, built alike; a second author agrees on 40 of 40 results (results/plan33/private.txt, counts only). The implementer did not read them |
| Public expected results | by hand by a separate author; implementer's calculation, written before they were there, agrees on 20 of 20; the reviewer worked them out again |
| Trace and scorecard with unavailable values | `process.py show B` / `show C` (results/plan33/show.txt) |

## Common acceptance
| Run | Commit | Result |
|---|---|---|
| 1, acceptance/20270102-100827 | d37f643 | **52 of 53.** Unit tests: the checkout folder was called `p33`; the leak check looks for the folder's name in all text and most likely met it by chance in random names. Alone it passed three times. Check unchanged; later checkouts have the full name |
| 2, acceptance/20270102-103655 | 6a242b0 | **43 of 53.** A KICKS session on copy a hung while `refresh` left it (25 of 26 checks had passed). It stayed logged on, so nine later tests there failed with "IN USE". **Cause of the hang unknown.** Ended by reconnecting and PA1, without an operator command (RUNBOOK) |
| 3, acceptance/20270102-110250 | 6a242b0 | **53 of 53** |

Demonstrations: real 3270 with a transfer and a completed day on staging copy a, 27 screens (results/plan33/smoke.txt); .NET bank on its own data, `webtest.py demo` (results/plan33/web.txt). Normal MVS healthy, no exposed listener, both control records 00000000; the owner's .NET bank answers. The normal MVS got no test data, only display commands and two read-only jobs.

## Independent QA
docs/qa/plan-33-review.md: first FAIL, then twice PASS WITH FINDINGS. All findings repaired or disclosed; the last two, low, after the last review.

## Tokens and cost
| Item | Value |
|---|---|
| Paid model runs | none, 0 USD |
| Remaining daily allowance | unavailable: not visible to the session. So the 30% reserve could be planned but not measured |
| Helper agents, as the client reported | author 83,905; second author 66,184; reviewer 59,817, 83,757 and 91,910 at the end of its three rounds (unclear whether the later ones contain the earlier) |
| This session itself | unavailable |
| Compared with the plan | the estimate was 7 to 10k *generated* tokens; the numbers above are another measure (most likely with input), so it can not be checked |
| Human active time | unavailable, not measured |

## Limits
- Scripted runs only. Times in them are invented and marked "simulated".
- Author, second author, reviewer and implementer are models of one family in one session, kept apart by folder and instruction.
- The rule labels of the sealed tasks are judged by hand; those of the public task were partly wrong at first.
- A runner that gives one context two names would not be noticed.

## Open questions for the owner
1. Is B a fair picture of a conventional process, although most of its roles see only the document before theirs?
2. Should a person really do one task, timed, so that arm A exists?
3. Is the comparison worth its price? Three blocks are twelve runs; with the proposed limits at most 24 USD.

## Rollback
Delete nothing: `git revert` of the plan's commits is enough. The sealed folder `process-1` can stay; the older checksum would then no longer match.

## Next checkpoint (proposed, not started)
Plan 33, second slice, without a paid run: the runner in the closed boxes, role instructions, limits, matching rule and checked labels, frozen as version 2 and rehearsed with a scripted model. Only then a request for one block.
