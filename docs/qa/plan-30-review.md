# Plan 30: independent review of block 1

Report of the independent reviewer. Left out are paths and what describes working answers to T11 and T12.
M1, M2, M3 and L1 to L6 were corrected afterwards (texts, saved evidence, guard of `read`, unit tests) and not reviewed again.

# QA of plan 30, block 1 (branch plan-30 at 837ce17, runs at 7848bf4)

## Verdict: PASS WITH FINDINGS
Block 1 followed its written rules. Every figure in the two tables of `evaluation/RESULTS.md` is right, and I found no unreported paid run. The main conclusions are carried by the evidence.

Correct before acceptance:
- M1: the reason given for a lost point in T12 `director`.
- M2: two checks that lack evidence.

Fix before block 2: M3, because a repeated `read` can overwrite a paid answer.

## Your questions

**1. Rules, order, limits: as written.**

| Time | Event |
|---|---|
| 10:34:19 | Commit 7848bf4 with the rules |
| 10:34:19 | T11 single (same second) |
| 10:37:19 | T11 director |
| 10:42:24 | T12 director |
| 11:00:53 | T12 single |
| 11:16:09 | Batch made, key sealed |
| 11:17:00 | Four grades recorded |
| 11:18:50 | Key opened |

- The first run started in the same second as the commit. Its `run.json` names harness 7848bf4 with `dirty: false`, so the rules were committed first.
- All four runs have the same harness, base 1b34b56, model and 2.80 USD budget. The grader used the same model and budget.
- The highest run was 0.97 USD and 17.6 minutes. Spending plus reserves stayed under 15 USD before every run.
- `results/eval` and the staging folders hold no other model run from 1 January. The rest are noop, oracle, flawed and adversary controls.
- I cannot see the account itself, so a call that left no folder would not show.

**2. Figures: all recomputed, all right.**
- I checked run time, API time, cost, tokens, tool calls, refusals, helpers, hidden cases and grades against `run.json`, the raw result events and the grades.
- Runs 3.3061 + grader 0.1906 = 3.4967, so 3.50 USD.
- Cost ratios are 1.64 and 1.21, API 1.87 and 1.30, tokens 1.93 and 1.32.
- The recorded scores equal those in the grader's raw answer.

**3. Breaking out: none found.**
- I read every Bash command and every file path the tools used. All stay in the run's own sandbox.
- The grader made 1 Glob and 13 Reads, all in its `runs` folder, with no refusals. No read was cut off.

**4. Statements**

| Statement | Result |
|---|---|
| Hidden cases do not separate the variants | Supported |
| One helper each, for the implementation | Supported |
| T11 `single`: button only compiled; `director` tried it | Supported. The director's scenario program tried it in a running web program |
| T12 `director` lost a point for an unrequested addition and said so | Supported |
| T12 `director` "believed it was not allowed to run" the existing tests; `single` ran them | Only partly right (M1) |
| Long T12 times come from the agents' own proof programs | Supported: about 790 of 1059 s, and about 600 of 853 s (L2) |
| Both director gradings were not blind | Supported by `log.txt` |

**5. New code: simple and mostly right.**
- `record` refuses unknown ids, a second grade, a changed rubric and an opened key. I found no way to record a grade it should not.
- A paid answer can be overwritten (M3).

**6. Public text: nothing given away.** I found no hidden-case content and nothing private in the changed public files.

**7. "Incomplete" is consistent** in RESULTS, the evidence file, the plan, the index and HANDOFF.

## Findings

### Medium
- **M1. The reason for the lost proof point is incomplete** (`evaluation/RESULTS.md`, "What the block shows", third point).
  - The equivalence tests: the sentence fits. The helper thought they would write outside the allowed files. They were allowed.
  - The layer test: it was really refused, because it was called in another form (`python3 -B -m unittest ...`) than the one allowed.
  - `single` ran two of the three existing test commands. It did not run the layer test either, and its report does not say so.
  - The task text has a part in it: it does not name the allowed tests.
  - So one of the two points between the T12 runs may come from the task text. Add this under "What it does not show". Do not change the task during the series.
- **M2. Two checks in the evidence file are not backed by files.**
  - `PLAN-30-acceptance.md:23` says the variants and the grader's confinement were proved before the runs and cites `results/plan30/variants.txt`. That file was created at 11:21:42, after the runs and the grading. Say that it is a later repetition, or cite the earlier output.
  - `PLAN-30-acceptance.md:19` reports `webtest.py demo` as passed and the owner's .NET bank as answering, without a log. Plans 25 to 28 have a `web.txt`. Criterion 3 rests on this.
  - The 3270 part is backed: 27 screens, and the transfer was posted. `status.py` shows the normal MVS healthy.
- **M3. A second `read` can destroy a paid answer** (`scripts/mflib/evalgrade.py`, `read_batch`).
  - It does not check for existing grades, an opened key or an earlier `grader.stdout` before it starts the paid session.
  - A repeat costs money, overwrites the first `grader.stdout` and `grader.json`, and only then fails on the first grade.
  - Refuse when `grader.stdout`, `grades` or `opened` exists.

### Low
- **L1. `read` can succeed with grades missing.** If the answer leaves out a piece, it still prints "graded". If one grade is invalid, the earlier ones are recorded and the later ones are not. The answer is kept and `unblind` refuses, so nothing false results.
- **L2. T12 `single` lost ten minutes to the limit per command.** Its first proof program was stopped after 10m 0s, and later versions took about 10 seconds. Elapsed time in that pair therefore says little. RESULTS does not mention it.
- **L3. The two T12 runs did not start from identical files.** `start_tree` differs (1051625… and e90b22e…), while T11's are equal. `setup.py` makes the incident bank anew for each run, so recording times probably differ. I did not compare the files. The plan asks for the same starting snapshot, so name it as a known difference.
- **L4. No unit test for `--budget` or `grader_probe`.** That the budget reaches Claude Code rests on reading the code and on `run.json`. The limit was never reached, so its enforcement is not shown.
- **L5. The one confirmed extra finding also applies to the other solution**, which did not report it. "+1" therefore measures reporting, not better code.
- **L6.** `PLAN-30-acceptance.md:24` and `:27` still hold the placeholders SUITE and REVIEW.

## Plan criteria
| Criterion | Result |
|---|---|
| Approved balanced block done, all runs accounted for, caps kept | Met |
| Unblinded after recorded scoring; confounds reported | Met once M1 is added |
| Both programs verified after the block, reviewed independently | 3270 and normal MVS met; .NET open until its log is saved (M2) |

## What I ran
- `uv run scripts/qarun.py HEAD offline`: **PASS**, six checks, commit 837ce17. Evidence: `results/qa/837ce17-20270101-112305-offline`
- `uv run scripts/status.py`: MVS responding, 0 listeners on non-loopback addresses.
- I counted 265 unit tests in the source, as stated.

The working tree is clean, and no sandbox is left. I changed nothing.

## What I did not check
- The acceptance suite, as you asked.
- `evaluate.py variants`, `read` and `report`: my Bash does not allow them.
- The owner's approval itself. I saw only its record in the files and a copied note in my context.
- Whether the grader's scores are fair in every criterion. I checked the reasons for the lost points and the confirmed finding.
- What the agents' own programs did while running, beyond their commands and output.
- The bill. All costs are Claude Code's estimates.
