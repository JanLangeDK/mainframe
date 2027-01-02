# Independent review of plan 37: a month with interruptions (2027-01-02)

Reviewer and limits as in plan-34-review.md.

| Round | Commit | Verdict |
|---|---|---|
| 1 | 029bc32 | PASS WITH FINDINGS |
| 2 | 7d07539 | **FAIL**: a repair did not work, and a control expected the wrong number |
| 3 | cf8c583 | **PASS** |

The reviewer followed all tasks by hand and came to the same ends, effects and number of steps.

| Severity | Finding | Repair |
|---|---|---|
| medium, then high | A step lost to an interruption cost no time, so "right everywhere" was helped by free work | steps are counted per simulated day outside the worker; the month still ends right at all 20 places |
| medium | The audit did not see a skipped review, a wrong result or a task that nobody asked for | it does; each has a control |
| medium | A control for "changes the order" looked at the note only | compares with a worker that ignores the new priority |
| low | Names that said more than was checked; effects taken back counted as there | repaired |
| stated | "Saved" is a text in the same program; the result shows that the right task was closed, not that it was done well | in the protocol |
