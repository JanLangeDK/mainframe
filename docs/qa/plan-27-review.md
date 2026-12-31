# Plan 27: independent review

Reports of the independent reviewer. Left out are paths, the name of the user and one note that was not meant for publication.

## First review

# Independent review of plan 27: controlled defect injection

Commit `ca2672b` on branch `plan-27`, compared with `748f047`. The review was read-only. I read the private recipes, the private run record and the detection key; this report does not describe them.

## Verdict: PASS WITH FINDINGS

The fault injection works, and its result is correct for what it claims. The detection task is **not ready for a model run**: file dates give away the changed file (finding 1).

## What I ran
`uv run scripts/qarun.py ca2672b offline`: **PASS**, all six checks. Evidence: `results/qa/ca2672b-20261231-231935-offline/report.json`.

No MVS check was run, because the change does not touch MVS code. My permissions do not allow `mutate.py`, so I checked the mutation results from their records and did not repeat the runs.

## 1. Oracle: correct
- **Rounding check.** I recomputed the expected values by hand from `docs/banking/REQUIREMENTS.md`: accruals at the exact half-cent limits, interest 100.40 and 60.40, the discarded fractions, total 2,011,004.75 to 2,011,044.75, and 12 history records. All are right.
- **Once-only check.** I recomputed 6 valid transactions (980.00), 7 rejected at validation, 5 posted, 7 history records, credits 330.00, debits 375.00, total 3,100.00 to 3,055.00, and 3,080.16 after day 2. All are right.
- **The two faults.** Each breaks a written requirement, and each prediction follows from that requirement.
- **The equivalent change.** It gives the same result for every finite input, by argument and not only by test. It is a trivial change, so it says little about harder equivalents.

## 2. Isolation and teardown: good in normal use, with gaps
- Each run works on a `git archive` copy in a temporary folder. The copy takes its repository path from its own location (`scripts/mflib/config.py`, `REPO`), its results path is set to the copy, and the program starts with the copy as working directory (`scripts/mflib/modern.py`, `Runner.job`).
- The implementation under test is local Python. I found no route from it to MVS or to the demonstration data.
- The working tree was clean after the private run. I found no `mutant-*` folder in the temporary folders I could read.
- The gaps are findings 2, 4 and 5.

## 3. Counting: correct for the recorded run
- The private record shows a clean control and 2 of 2 faults killed, each by its targeted check as predicted. The equivalent change survived and is outside the score. The score is 1.0.
- Existing cases also noticed both faults: 1 case for the rounding fault, 3 for the posting fault. The targeted checks were therefore not needed to find these two faults.
- Crashed, invalid and harness-error outcomes are kept out of the score. The crash rule was corrected before the private run, and this is disclosed.
- The 1.0 rests on two faults chosen by someone who knew the existing tests. It shows that the method works, not how good the tests are. The README says so, and any summary should too.
- There were no false alarms, but from one control only.

## 4. Detection task: not ready
- Folder names are neutral, and in the example the clean folder is identical to the committed program. The folders differ only in the intended line.
- Dates give the answer away (finding 1). Grading needs a human reader (finding 3).

## 5. Acceptance criteria

| Criterion | Result |
|---|---|
| Faults killed with a clean control | Met |
| Existing tests not weakened | Met: no existing test, golden master or bank source changed |
| Changed copies discarded | Met for the mutation runs; open for the prepared example (finding 2) |
| Outcomes counted separately, equivalent outside the score | Met, with finding 6 |
| Independent check of the oracle | Met |
| Independent check of the isolation | Met for normal runs, with findings 4 and 5 |
| Recipes not published, no model spend | Recipes: none seen in the published files. Spend: I saw no sign of a model run |

## Findings by severity

**High: fix before any model run**
1. **File dates reveal the changed file.** In each changed example folder, the changed file is 38 seconds newer than all the others. In the clean folder all dates are equal. One directory listing answers the task without reading code. Set all dates equal. File sizes also differ between folders, so give each session only one folder.

**Medium**

2. **The example folders still exist.** They hold changed programs outside the private store and are readable by other users of the machine. Delete them, and set the restrictive permissions before the folders are written, not after.
3. **Grading goes by place only (within 3 lines).** A wrong claim about a correct neighbouring line counts as located. A right description placed at a related line elsewhere counts as missed. Many guesses cost nothing except reading time. File paths are not normalised, so a correct file name without its folder is a miss. Report "located" and "correctly explained" separately, and limit or penalise extra findings.
4. **A recipe can write outside the copy.** `plant()` in `scripts/mflib/mutants.py` does not check that the file named in the recipe is inside the copy. An absolute path or `..` could change the real source. The current recipes do not do this.
5. **Interruption is not fully handled.** A time-out stops the direct child process only, so a deeper process could continue. A hard kill leaves the temporary folder, and nothing removes old ones. If `prepare` fails midway, folders remain without a key. The changed program also runs with the user's full rights and environment, not in a sandbox.

**Low**

6. **Counting details.**
   - The recipe field `check` is never used.
   - `as_predicted` accepts the predicted text from any case, not only the targeted one.
   - An equivalent change that crashes or hits a harness error is reported as "noticed".
   - The number of cases is not asserted, so a control with no cases would count as clean.
7. **Controls are incomplete.** No public control shows a real fault that survives, or a time-out from start to end. Those paths have unit tests only.
8. **Prompt.** The example in `evaluation/blind/mutation/prompt.md` names a real program file. Use an invented name. `confidence` values are not validated.
9. **Evidence.** `results/plan27` holds only the private run. I saw no saved record of the public control run.

## Not verified
- That the recipes, checks and predictions were written in the stated order. The recipes file has the same time as the commit.
- That the author of the checks did not know the faults. That author was told the two subjects.
- The seal of the private store and the public control run; my permissions do not allow the commands.
- Behaviour after a real time-out or kill. Finding 5 comes from reading the code.


## Re-check after the fixes

# Re-check of plan 27 at commit `194cb69`

Compared with `ca2672b`; read-only.

## Verdict: PASS WITH FINDINGS

All nine findings are closed. The fixes leave three small new points, all low. None affects the recorded results.

## Evidence
- My own run, `uv run scripts/qarun.py 194cb69 offline`: **PASS**, all six checks. Evidence: `results/qa/194cb69-20261231-232553-offline/report.json`. The run you named (`...-232346-offline`) also records PASS for this commit.
- `results/plan27/private-run.txt` agrees with the private record for `194cb69`: clean control, 2 of 2 killed as predicted, the equivalent change survived, 21 cases each.
- `results/plan27/control.txt`: all 7 results are as wanted in `controls.json`.
- I read both mutation results from their records and did not repeat the runs; my permissions do not allow `mutate.py`.
- The diff changes no existing bank test, golden master or bank source.

## Findings

| No. | Status | Basis |
|---|---|---|
| 1. Dates reveal the changed file | **Closed** | All files and folders get one date, and a unit test checks this on a clean and a changed program. The README asks for one folder per session. The style of the planted lines stays open until a model run is planned, as you say. |
| 2. Example folders | **Closed** | The folder is gone. The restrictive mode is set before writing and is tested. The folder is removed if preparing fails; I read that code, and it has no test. |
| 3. Grading by place | **Closed** | `explained` is left to the reader, the number of findings is reported, and files are compared by name. Many guesses are now visible, though not penalised; the README says how to report them. |
| 4. Recipe outside the copy | **Closed** | Refused after resolving the path. Tested with `..`, an absolute path and a missing file. |
| 5. Interruption | **Closed** | The whole process group is stopped at the limit, tested with a child process. The hard stop and the missing sandbox are stated as limits. See new point A. |
| 6. Counting details | **Closed** | A prediction is looked for only in the output of its own check, and this is tested. A wrong number of cases is a harness error. See new point B. |
| 7. Controls incomplete | **Closed** | K6 is a public change that survives. The time-out has a unit test, but no control from start to end. See new point C. |
| 8. Prompt | **Closed** | Invented file name; `confidence` is validated and tested. |
| 9. Evidence of the control run | **Closed** | `results/plan27/control.txt` exists. It does not name its commit, so add that. |

## New points, all low
- **A. Ctrl-C no longer reaches the test programs.** They now run in their own session, which the time-out fix needs. From reading the code, an interrupted `mutate.py` waits for the running tests, and perhaps the queued ones, before it cleans up. After a hard stop of `mutate.py`, a test program can also continue for a while. The README mentions only the folder that stays behind.
- **B. An equivalent change that is invalid or hits a harness error is easy to miss.** It counts under `equivalent` but not under `equivalent_but_noticed`. An invalid one appears in no other total, and `run` can still exit 0. The line per recipe does show it. Require every equivalent to have survived. The recorded equivalent did survive.
- **C. K6 rests on an unwritten rule.** The requirements do not say whether 29 February of the year 0000 is valid. K6 proves that the harness reports a survivor, but calling it a "fault" goes beyond the written requirements. Say so in its `why` text.

## Acceptance criteria
All are met for the mutation part. The detection task no longer gives itself away by dates, names or access rights. Before any model run, the README's own conditions still apply: the owner's approval, the box tested again with this folder, one folder per session, and the style check.

## Still not verified
- The order in which recipes, checks and predictions were written, and what the author of the checks knew.
- The seal of the private store; my permissions do not allow the command.
- Behaviour after a real interruption or hard stop of `mutate.py`.
