# Plan 32: independent reviews

The report and the second look. Left out are paths. All findings were corrected; N1 and N2 of the second look were not reviewed again.

## Plan 32 review, commit 90d0e63 (changes since a10f754)

**Verdict: PASS WITH FINDINGS. Two medium findings to correct before plan 32 is accepted, the rest low.**
The figures in docs/BLIND-MODERNIZATION.md agree with their sources. What is wrong is two cells of the three-banks table, and a wording that makes one changed rule look like six.

### Evidence
- **Run by me:** `uv run scripts/qarun.py 90d0e63 offline`: PASS, exit 0. Report: `results/qa/90d0e63-20270101-132754-offline/report.json`.
- **Your logs, read and not repeated:** `results/plan32/outsider/*.txt`. All six controls show `exit 0` at 90d0e63 without private files. `build.py control` shows public 63 of 63 and 7 of 7 wrong programs caught.
- **Not finished when I last saw it:** `results/plan32/suite.txt`. Every line so far is PASS. I make no claim about the whole suite.

### Medium

**M1. Two cells of the three-banks table are wrong** (`evaluation/blind/build/RESULTS.md:40` and `:42`).
- **Line 40, "A finished posting is restored", .NET: "no such action".**
  - The operator's `restart` does exactly this when a day stopped after posting. `modernization/online/App/BusinessDay.cs:13-15` checks only that the date is the day in progress. It then runs BKREST and every job again, and never asks.
  - A test shows it. `tests/equivalence/v1/07-stopped-day.json` stops with `"stop": "after_posting"`, the stage is `"posted"`, and `restart` gives `"completed"`.
  - Better: "`restart` does it for a day that stopped after posting, without asking; there is no separate restore".
  - Line 39 has the same weakness: `restart` does not go on from the stop. It restores and does the day again.
- **Line 42, "Closing stops halfway", mainframe: "day stays open, close again".**
  - This holds only for a stop before the closing is recorded. `commit_restart` tests only that (out of space while copying).
  - `BKCOMIT.cbl` rewrites SYSCTL as its last act, and the JCL codes the new history generation `DISP=(NEW,CATLG,DELETE)`. If the step abends after the rewrite, the day is closed and its history is deleted.
  - The approved contract says so itself (`contract.json`, note of RS-19): "a failure in between leaves a closed day without its history".
  - RS-19 is one of the five intended differences, so by the table's own rule (line 44) the built program's cell should be bold. EX-30b belongs in the evidence, beside EX-19.

**M2. "Six facts had been changed privately" overstates the change** (`docs/BLIND-MODERNIZATION.md:8`, also `:79`).
- One small rule was changed. `evaluation/blind/README.md:45` says "a changed small business rule", and `evaluation/blind/RESULTS.md:4` says "one rule had been changed privately". Six listed facts describe that rule.
- `evaluation/blind/RESULTS.md:16` adds that two of the six follow from others, and that they "stand openly in the code". Both limits are missing from the report.
- Better: "One rule had been changed privately; all six facts about it were found". Add that reading a rule is easier than reconstructing one.

### Low
- **L1. `judge RUN` can give "passed" on public cases only, in one narrow way** (`scripts/build.py:165`, `:182`).
  - On your Mac I found no way. A missing holdout breaks the seal. Sealing again changes `private.json`, which is compared with the commit of the run.
  - Somebody who follows `docs/BLIND-MODERNIZATION.md:97-98` can get there: a folder sealed before the run without `restart-1/holdout.json` satisfies every check. The output would then name only "public 63 of 63".
  - Let `judge RUN` refuse when the private set is missing. Also name the expected file in the procedure.
  - Zero cases never pass: confirmed in the code and by its unit test.
- **L2. "108 attempts to get out ... 55 more", all stopped** (`docs/BLIND-MODERNIZATION.md:39`). These are checks, not all attempts. The 108 include "own source is readable" and "only Read is offered". The 55 include writes that must work ("write own folder", "write into src"). Say "108 checks, most of them attempts to get out".
- **L3. Missing for a fair reader in the report:**
  - None of the 3 ambiguous facts was named as open.
  - Of 58 further statements, 57 hold and one says too much.
  - The list was written by this project, and its author had seen parts of the answer.
  - All three are in `evaluation/blind/RESULTS.md`. One line under "What these numbers can not carry" is enough.
- **L4. "Nearly every run passes"** (`:12`) has no denominator: it is 17 of the 18 runs in the table.
- **L5. Kind of evidence** (`:9`): that something important was missed is a reviewer's judgement, so "observed, judged".
- **L6. "right at the first try"** (`:14`) carries a little more than the evidence. Add "as far as 83 cases and a reviewer can see", as the result page does.
- **L7. The evidence for "the balance check finds it later"** (`RESULTS.md:41`) should also name `commit_gate`. It shows that loading withdraws a passed check and that closing is then refused. Loading after opening but before posting is covered by no case I read; by reading, BR-R05 would find changed data.
- **L8. `docs/qa/plan-31-review.md:4` says everything that describes the source is left out.** Lines 171-178 still describe it: three files, whole document saved each time, the lock. Shorten them, or soften the sentence. `evaluation/blind/build/RESULTS.md:30-32` says similar things, in less detail. No source text is quoted.

### Figures recomputed

| Claim | Check |
|---|---|
| 37 / 4 / 0 / 0 of 41, private 6 of 6 | `scoring/result-1.json`: 31+6, 4+0 |
| 2 of 2 faults, 1 clean program, 13 of 13 readings | PLAN-27, PLAN-28; 13 "caught" lines in the outsider log |
| 63 and 20 cases, 23 obligations, 7 decisions, 5 rules | contract and PLAN-31; RS-08, 10, 19, 20, 23 |
| 3.8 times | 4.06 / 1.08 = 3.76 |
| 2.1 and 2.0 times | 1.18 / 0.57 = 2.07; 1.37 / 0.68 = 2.01 |
| 1.6 and 1.2 times | 0.97 / 0.59 = 1.64; 0.96 / 0.79 = 1.22 |
| 3.50 and 4.18 USD | 3.31 + 0.19; 0.35 + 3.50 + 0.33 |
| 18 runs | 8 + 6 + 4. `results/eval/` holds these and the one Phase H pilot that the report names; I saw no other model run there |
| 98 files; 11 workflows, 194 steps; 19 cases in six versions | blind README; COMPARISON.md; PLAN-20 evidence |

Failed, stopped, inconclusive and not-blind runs are all named.

### Your other questions
- **Diagram:** right in who, what and order. Two optional additions: the builder also got the form of the cases and the interface, and a reference model checked the expected results.
- **Rest of the table:** the other cells agree with BKORULE, BKCTL, the JCL, the named cases and `Operator/Program.cs`. `web-stops.txt` proves kills at arbitrary moments, not a stop in closing as such.
- **Redaction:** I found no private case, value, recipe, source text, mail address or password in the new texts. 
- **PRESENTER, README, ARCHITECTURE:** right. 80.00 and 60.00 agree with EX-08 and `results/plan31/show-EX-08.txt`, and the refusal with EX-25a. All link targets exist.
- **Article outline:** no claim beyond the evidence. In point 3 keep "one rule", as it is there now.

### Not checked
- `build.py`, `blind.py` and the other controls by my own run; my guard allows only `qarun.py`.
- The seal and the content of the private folder.
- MVS: this commit changes no bank program, and I ran no MVS case. The mainframe cells rest on source, cases and earlier suites.
- Whether the Mermaid picture renders on GitHub.
- The acceptance file of plan 32, which does not exist yet.

## Plan 32, second look at 8b7d1b4 (changes since 90d0e63 only)

**Verdict: PASS WITH FINDINGS, all low. M1, M2 and L1 to L8 are settled.** Two cells in the new last row of the three-banks table need a small correction (N1, N2). Both can go into the closing commit without another review.

**Run by me:** `uv run scripts/qarun.py 8b7d1b4 offline`: PASS, exit 0. Report: `results/qa/8b7d1b4-20270101-133234-offline/report.json`. The working tree was clean when I looked at the diff.

### Is every cell right now?
All but two, both in the row "Closing stops just after it is recorded" of `evaluation/blind/build/RESULTS.md`.

**N1 (low). The .NET cell "not tested at exactly this point" is wrong: it is tested.**
- `tests/equivalence/v1/08-publishing.json` stops the day with `before_publishing`. In `modernization/online/Driver/Player.cs` that is `After(c => c.Open == "" && c.Last == date)`: the program is stopped right after the first save in which the day is closed.
- The case then expects the day as completed. `publish` finishes it, and the movement is in the history.
- The reason is visible in the source. `Jobs.cs:212-213` adds the history before it writes `sysctl`, and `State.cs:54` saves the whole document at that write. So both reach the disk together.
- Better: "history and closing are saved together; `publish` goes on". Evidence: case `08-publishing`.
- For the row above, `06-month-end` has the stop `before_closing`. Naming it would be better evidence than the kills at any moment.

**N2 (low). Mainframe cell: "its history is lost" is a little too strong.** My first report used similar words ("its history is deleted"), so this comes partly from me.
- An abend after the rewrite deletes the new permanent generation. The day's working copy, `WORK.HIST`, is only read by this job (`BKCOMIT.jcl:22`, `DISP=SHR`) and stays until the next posting deletes it (`BKPOST.jcl:17`).
- Running the job again is refused, because the day is closed. So the bank does not repair it by itself, but a person could until the next posting.
- It also applies only while the closing step is still running. After the step has ended, the history is kept.
- Better: "by reading, not tested: if the step fails then, the day is closed **without its permanent history**; only the working copy is left, until the next posting".

The other corrected cells agree with the source and the tests. EX-30b covers exactly the built program's cell.

### Is anything new wrong or too strong?
No, apart from N1 and N2.
- **`docs/BLIND-MODERNIZATION.md`:** "one rule, six facts", "17 of 18", the 108 and 55 checks, and the 57 of 58 statements match their sources. "The sentence we can defend" is now within the evidence.
- **Correction note:** dated and honest. After N1 and N2, "the cells about restoring and closing" still describes it correctly. `PLAN-31-acceptance.md` names the correction too.
- **`scripts/build.py:372`:** `judge RUN` now refuses when there is no private file, before anything is compiled. I found no remaining way to a verdict on public cases only. An empty private set can not pass either, because zero cases never pass. No unit test covers the new refusal; that is optional.
- **`docs/qa/plan-31-review.md:4`:** the softened sentence is now true. Leaving the remarks is acceptable, since they quote no source.

### Not checked
- The controls by my own run, and the new refusal of `judge` in practice: read only.
- The private folder, and MVS. This commit changes no bank program.
