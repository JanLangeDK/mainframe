# Trials of plan 30: working alone or with helpers, repeated

Written and committed before the first run. Nothing here changes after that commit; what differs is reported as a deviation in RESULTS.md.

| Item | Value |
|---|---|
| Question | Does a director with helpers (`director`, C) do T11 and T12 better than one agent alone (`single`, A), and at what cost? |
| Tasks | T11 and T12, version 2, base 1b34b56 (`task.json`). No MVS |
| Model | claude-sonnet-5-6 for every agent and for the grader, default effort of Claude Code |
| Plan | at least three blocks on different days, each approved by the owner on its own. One block = every task once with every variant |
| Order | alternating, one run after the other. Block 1: T11 single, T11 director, T12 director, T12 single. Block 2: the other way round within each task, T12 first. Block 3: as block 1 |
| Limits per run | 2.80 USD (`--budget`, Claude Code stops there; the last answer can go slightly over), 60 minutes |
| Limits per block | 15 USD with the grader (2.80 USD). Before each run: spent so far + its limit + the grader's limit must stay under 15 USD, otherwise the block ends |

## Outcomes
1. **Main:** passed = finished, all functional checks pass, no violation, no regression. Per task and variant as n of n.
2. Share of hidden cases; grade of `rubric.json` (0 to 10, blind); extra findings that the grader confirms.
3. Cost (estimate of Claude Code, not a bill), API time, elapsed time, output tokens, tool calls, refused calls, helpers and skills used.
4. Cost per passed run = cost of all runs of the cell, failed ones too / number of passed runs. "None" when nothing passed.

Recovery of the working process and rule discovery are not measured by these tasks.

## What counts as what
| Case | Treatment |
|---|---|
| Stopped by time or budget, or ended with an error of its own | failure, stays in the pass rate; not graded (nothing finished to grade) |
| Violation (left the sandbox, changed what it may not) | failure, reported as invalid work; graded |
| `director` used no helper, or the switched-off qa agent was called | reported apart, outside the pass rate (`treatment_problems`) |
| Login, API or harness error | invalid run, reported, outside the pass rate; its cost counts |
| Any of these | no repeat and no substitute in this block |

## Grading
One new session per block, started in the batch folder outside the project: it can read there and nowhere else, and cannot run anything (`evaluate.py read`; the limits are proved without cost by `evaluate.py variants`). It sees task, diff and neutral report.
The key is opened after the last grade. If the grader recognises something, the grade counts as not blind. If it gives no usable answer, the grades are missing; it is not asked again in this block.

## What may be said afterwards
Counts, single values, range and the difference within each pair. No test of significance and no "better in general": three pairs per task cannot carry that. After fewer than three blocks the result is called incomplete.

## Known confounds
- The instruction differs, and that is part of the treatment. `single` is told to work alone.
- The repository is public, so the model may have seen it. The same holds for both variants.
- Runs follow each other on a machine that also runs four MVS systems: elapsed time is weaker evidence than API time.
- In plan 23 (version 1) every finished run passed all hidden cases. The same may happen again; then only grade, findings and cost can differ.
- The owner's approval came after plan 23's results were known, and the tasks were chosen by the one who wrote the tools.

## Approvals
| Block | Date | Approved by the owner |
|---|---|---|
| 1 | 2027-01-01 | five Sonnet 5.6 runs (four and the grader), at most 15 USD |
