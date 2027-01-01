# Plan 30: repeated AI comparison trials — inconclusive after block 1 (2027-01-01)

**Result: four approved runs and a blind grading session were made inside the limits. Every run passed; working with a helper cost more in both tasks. One block cannot say which way is better.**

| Item | Value |
|---|---|
| Approval | owner, 2027-01-01: five Sonnet 5.6 runs, at most 15 USD. Used: all five runs, 3.50 USD (estimate of Claude Code) |
| Rules before the first run | evaluation/TRIALS-PLAN-30.md, commit 7848bf4, also the harness of every run (clean checkout) |
| Tasks | T11, T12, version 2, base 1b34b56 |
| New | `--budget` of a run, `evaluate.py read` (grading session outside the project), its free proof in `evaluate.py variants` |
| Results | evaluation/RESULTS.md |
| MVS | not used by the runs. No configuration change |

## Criteria
| Criterion | Result |
|---|---|
| One approved balanced block completed, every started run accounted for, limits enforced | 4 of 4 runs finished, none repeated or left out; highest run 0.97 of 2.80 USD and 18 of 60 minutes |
| Key opened only after recorded grading; fidelity and confounds reported | log.txt: four grades, then the key. Both director runs were **not graded blind**; each used one helper. Listed in RESULTS.md |
| Both programs verified after the block | 3270 with a transfer, 27 screens (results/staging-a/smoke/20270101-111719.txt); .NET bank `webtest.py demo`, pass (results/plan30/web.txt, repeated after the review); normal MVS healthy, the owner's .NET bank answering |
| Repeats need a new approval | the owner closed the series as inconclusive; blocks 2 and 3 were not made |

## Checks
- Before the runs: T11 and T12 tell the reference from nothing and from a known wrong solution; variants A to D differ as wanted; the grading session reads its batch and nothing else; 265 unit tests and the offline check. The output of the variants check from before the runs was not saved; results/plan30/variants.txt is a repetition after them with the same code.
- Acceptance suite at 7848bf4: **53 of 53** (results/acceptance/20270101-111925). Afterwards only the guard of the grading command and its unit tests changed (0ce9712); unit tests and offline check pass there.

## Independent QA
docs/qa/plan-30-review.md: PASS WITH FINDINGS. All figures were recomputed and right; no unreported run was found. M1 to M3 and the low points were corrected afterwards and not reviewed again.

## Limits
- One run per cell. No claim about one way being better.
- Both tasks are passed by every finished run so far (plan 23 and here), so more blocks will mostly measure cost and grade.
- A report can show that somebody else did the work even when all names are replaced.
- Cost is the estimate of Claude Code, never the bill.

## Show it
`uv run scripts/evaluate.py report` (last rows), and the table in evaluation/RESULTS.md.
