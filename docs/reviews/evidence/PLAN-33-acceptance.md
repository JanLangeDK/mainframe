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

## Second slice, 2027-01-02: the runner — accepted; trial still not run
| Item | Value |
|---|---|
| New | protocol version 2 with model, effort, limits, instructions and matching frozen (sha256 of `frozen.json`: 4a7480d897473031…); `scripts/mflib/procrun.py`, `procscript.py`; `process.py rehearse`; D-054 |
| Controls | 75 of 75; **36 of 36 rehearsals** with a scripted stand-in, in the closed box |
| Sealed tasks | wrong rule labels corrected after the curator's check, one hidden case changed; second author agrees on 40 of 40 |
| QA | [docs/qa/plan-33-runner-review.md](../../qa/plan-33-runner-review.md) |
| Common acceptance | [PHASE-P-common-acceptance.md](PHASE-P-common-acceptance.md) |
| Helper agents, tokens as the client reported | label curator 78,659 and 88,113; second author 60,694; reviewer 94,354 and 130,120 (with plan 34) |
| Paid runs | none, 0 USD. `process.py run` refuses: `approved_blocks` is 0 |

Not shown: that a real model keeps to the forms, or that the limits are enough.

## Block 1, 2027-01-02: measured
Approved by the owner: four runs, at most 10 USD. Run at dce6948; all four accepted, 14 of 14 hidden cases in each, 0.31 USD. Results and what they do not show: [RESULTS.md](../../../evaluation/process/RESULTS.md). Empirical trial: **one of three blocks; no statement about B and C**. The owner confirmed the 15 matches on 2027-01-02.

Found while starting it: a unit test called the real start of a paid block and was harmless only as long as nothing was approved. It spent nothing; since 72bd8bc it has settings of its own and no key.

## Closed, 2027-01-02
| Paid step | Runs | Hidden cases right, B and C | USD |
|---|---|---|---|
| Block 1, version 2 | 4 | 14 and 14 of 14, twice | 0.31 |
| Try, version 3 (no result by the protocol) | 2 | 19 and 19 of 22 | 0.50 |
| Try, version 4 (no result by the protocol) | 2 | 13 and 13 of 22 | 0.49 |

Each step had its own approval; together 1.31 USD. **Empirical trial: stopped by the owner, "no difference shown".** That is not a proof that the two ways are equal: the three blocks were never run. Human baseline: unavailable. Review of the harder task: [docs/qa/plan-33-harder-review.md](../../qa/plan-33-harder-review.md); version 4 had no further round of the reviewer, to save cost.
The suite on MVS was not run again: since 7d07539 only the experiment, its tests and documents changed.
