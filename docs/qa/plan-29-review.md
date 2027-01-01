# Plan 29: independent review

Reports of the independent reviewer. Left out are paths, what the hidden cases of T11 and T12 look at, and the notes that were not meant for publication. The low points N2 to N5 of the second round were fixed afterwards and not reviewed again.

## First review

# QA of plan 29 at a287625

## Verdict: PASS WITH FINDINGS
No high-severity finding. I found no way for an unfinished, invalid or unanswered run to pass. The incident claims hold.

Before acceptance:
- Save the output of `evaluate.py variants` as evidence (M1). I cannot run it, and no saved output exists.
- Correct what is claimed about blind grading (M2).

Before the next paid batch: fix M3.

## Your questions

**1. Can an unfinished, invalid or unanswered run pass? No.**
- `functional_pass = passed and finished and not violations` (`scripts/mflib/evaluate.py`, `verdict`). `finished` needs rc 0 and a subtype that does not start with "error" (`scripts/mflib/evalmetrics.py:95-98`). `passed()` also refuses errors and regressions (`scripts/evaluate.py:125`).
- Timeout and `error_max*` count as results. No result event, or any other `is_error`, counts as a harness error (`evalmetrics.py:82-92`).
- Two mix-ups remain, and neither leads to a pass:
  - A Claude process that dies without a result event is always a harness error, even if the agent's own work caused it. It is counted under Errors and as not passed.
  - A run stopped by its budget can still get a violation for an unanswered call (L1).

**2. `kill_inside` and the limits: right for the harness's own runs.**
- It only looks for processes whose working directory is inside that run's sandbox. Parallel runs have their own folders. The check tree is a sibling and is not touched.
- It can also end a person's shell standing in the sandbox, with everything that shell started (L2).

**3. Variants: by reading, the definitions differ as claimed.** For D that means the qa agent, its instruction and EVAL-QA.md. The scripted proof does not show:
- that the text in the differing options is equivalent. Differences in `--tools`, `--allowedTools` and `--append-system-prompt` are accepted without looking at the content (`scripts/mflib/evalvariants.py:64-68`);
- what helpers can do. They only answer "done". `.claude/agents/director.md:4` has the Agent tool, so a helper could start helpers of its own. Whether C's block on qa holds there is not tested;
- that a real model uses its variant. `treatment_problems` exists for that.

**4. T12 version 2: clear, and consistent with the mainframe source.**
- `OBEXTR.cbl:101-107` takes status E again plus new P. Its header says a day in progress is refused. So a repeated `day` takes the late request, and a restart does not.
- `CONTRACT.md` says nothing about late requests (L5).

**5. Blind grading.** The variant can still come through in the diff and the report. The order is enforced only inside the tools (M2).

**6. Weakened tests or changed history: none found.**
- Test changes are stricter or adapted to the new format.
- `RESULTS.md` only got a note, and the run folders of 31 December keep their dates.

**7. Acceptance criteria**

| Criterion | Result |
|---|---|
| 1. Deterministic tests; leftover code cannot pass | Met. The tests for process teardown and variant separation are skipped in my sandbox, so I confirm those by reading only |
| 2. Revised tasks discriminate; old validation kept | Met for T11 and T12 (noop FAIL, oracle PASS, flawed FAIL). T03, T04, T06, T07 and T09 were validated again. T01, T02, T05 and T08 were not (L3) |
| 3. QA validates variants and blind workflow; E optional | Definitions and workflow reviewed, E is refused as unavailable. Met once M1 is done and M2 is corrected or stated |

## The incident
| Claim | Result | Evidence |
|---|---|---|
| Only HERC02.BANK.* was touched | Confirmed | All 4,253 HERC0x names in the job output are HERC02.BANK. The only other permanent datasets in the IEF285I lines are SORT.MVS38.SORTLIB, SYS1.COBLIB and two catalogs, all KEPT |
| HERC02.OBANK.* was not touched | Confirmed | "OBANK" appears nowhere in the evidence. The hardcopy log shows no online-bank job after job 8034 (11:15, before the incident) |
| Programs are those of the current source | Confirmed by evidence, load modules not compared | All 23 programs of `banking/cobol` were rebuilt (jobs 8037-8059, RC 0 or 4). It was a noop run, and `banking/cobol`, copybooks and JCL are unchanged between 1b34b56 and a287625. The missing teardown therefore does no harm |
| Stopped between two jobs | Confirmed | The last job, 8269 BKREC, ended and was purged at 01:01:05. No later job is in the log. `status.py` at 01:11: MVS responds, nothing exposed |
| A day is left in progress | Consistent | BKREC for 20270131: REC RC 8, DONE flushed. HANDOFF.md:10 says so and gives the way back |
| The guard prevents a repeat | Confirmed by reading | `evaluate.run` refuses an MVS task on the normal ports before creating anything. `bank.may_reset` has no experiment exception (`scripts/bank.py:65-72`). `banktest.py:174` uses it. Only an explicit `--confirm` remains |

- The run was jobs 8036-8269, 234 jobs. The first one compressed the load library (RC 0).
- The single abend (SD37, BKCOMIT job 8146) fits the `commit_restart` case, which provokes an abend in that step.
- The batch test data from before the incident is gone. I did not check whether a backup holds it.

## Findings

### Medium
- **M1. No saved proof of the variants.** `evaluation/README.md:12` says `evaluate.py variants` proves the differences. `results/plan29/` has no output of it, and its unit test is skipped under QA.
- **M2. Blind grading is weaker than described.**
  - Only the report is neutralised. The diff loses nothing but EVAL-QA.md (`scripts/mflib/evalgrade.py:56-57`). T12 asks for INCIDENT.md with "how you proved it", so a mention of qa or helpers there reaches the grader.
  - The replacement "the author" is itself a hint. The README admits this for the report, but not the gap in the diff.
  - An unfinished run has an empty or odd report.
    - The tools enforce the order; a person or agent with file access is not prevented.
- **M3. The report mixes in runs the README says to leave out.** `cells()` (`scripts/evaluate.py:129-139`) counts runs with `treatment_problems` in the pass rate. Neither table shows `treatment_problems` or "not finished". A comparison of variants from this table would be wrong without anyone noticing.

### Low
- **L1.** `stopped` is true only for a timeout (`evaluate.py`, `execute`). README "Limits of a run" promises `unanswered` for any stopped run.
- **L2.** `kill_inside` (`scripts/mflib/proc.py:34-45`):
  - ends a person's shell inside the sandbox;
  - misses processes that changed to another directory;
  - reports 0 when `lsof` fails, which looks like "nothing left".
- **L3.** T08 needs no MVS, is not retired, and is missing from `validate-others.txt` without a reason. T01, T02 and T05 still need a validation on a staging copy.
- **L4.** The new skill is knowledge of the program; an advantage of B includes that. (Detail left out.)
- **L5.** The late-request rule is in the T12 prompt and the COBOL, but not in `modernization/online/CONTRACT.md`.
- **L6.** Gaps in the new T12 cases. (Detail left out.)
- **L7.** `evaluate.py validate` without names on the normal MVS now ends in an uncaught ValueError (`scripts/evaluate.py:63`) instead of a clean refusal with exit 5. It is safe, but it is the command most likely to be typed by mistake.
- **L8.** `limits()` rounds down to minutes, so a limit under 60 seconds is told as 0. The 10-minute limit per command is passed to Claude Code, but nothing shows that it is enforced.
- **L9.** Incident evidence:
  - the README in `results/plan29/normal-mvs/` is the general results text, not an account of the incident;
  - the compress job's output is only in `results/jobs/`;
  - the interrupted run has no `run.json`, so `report` does not show it.

## What I ran
- `uv run scripts/qarun.py a287625 offline`: PASS, six checks. Evidence: `results/qa/a287625-20270101-010709-offline`
- `uv run scripts/status.py`: MVS responding, 0 listeners on non-loopback addresses.
- Reading: the plan, the diff, the harness, T05, T11 and T12 with their check logs, `validate*.txt`, `probe.txt`, the incident's job output and the hardcopy log.

The working tree is clean. I changed nothing.

## What I did not verify
- `evaluate.py variants`, `validate`, `probe`, `blind`, `grade` and `unblind`: my Bash does not allow them. I relied on saved output and reading.
- `kill_inside` in action, and behaviour with a real model.
- The load modules on MVS byte by byte, and the present content of HERC02.BANK.* and HERC02.OBANK.*.
- The late-request rule by a run on MVS; I only read OBEXTR.
- The blind demonstration batch and the key. I did not open either, as instructed.
- I ran no check on a staging copy. The plan changes no COBOL or JCL.

## Second round

# QA of plan 29, second round, at 3606df9

## Verdict: PASS WITH FINDINGS (only low ones left)
M1, M2 and M3 are closed. All three acceptance criteria are met, each with the limit named below.

## Acceptance criteria
| Criterion | Verdict |
|---|---|
| 1. Deterministic tests; leftover code cannot pass | **Met.** New tests cover unfinished runs in grading, documents in a diff, and the table. The tests for process teardown and variant separation are skipped in my sandbox, so I confirm those by reading |
| 2. Revised tasks discriminate; old validation kept | **Met** for the revised tasks T11 and T12. T03, T04, T06, T07, T08 and T09 were also validated again. T01, T02 and T05 were still running: both files were empty when I looked. If one of them fails, this needs another look |
| 3. QA validates variants and blind workflow; E optional | **Met.** `variants.txt` shows A to D working as defined, and E unavailable. The blind workflow ran from start to finish once, but not fully blind, and not yet with the new rule for graders (N1) |

## Since the acceptance suite
Confirmed from `git diff a287625 3606df9`: 8 files, all evaluation tools, one of their tests, and documents.
- Changed: `scripts/evaluate.py`, `scripts/mflib/{evalagent,evalgrade,evaluate,proc}.py`, `tests/unit/test_evalgrade.py`, `evaluation/README.md`, `docs/DECISIONS.md`.
- No bank code, JCL, .NET code or MVS tool changed.
- `proc.py` is a shared file, but only `kill_inside` changed in it.
- The suite's `summary.json` names commit a287625 and has 53 suites, all with exit 0.

## First-round findings
| Finding | State | Evidence |
|---|---|---|
| M1 | Closed | `results/plan29/variants.txt`; the README says what a scripted model does not show |
| M2 | Closed | `neutral_documents` (`evalgrade.py`) changes only added lines of `.md` files. Unfinished and failed runs are refused before a folder is made. README and D-049 now say that only the tools enforce the order |
| M3 | Closed | `cells()` has the columns "Variant not used" and "Not finished", with a test. See N2 |
| L1 | Closed | `stopped=not record["agent"]["finished"]` |
| L2 | Partly closed, the rest accepted | An empty `lsof` answer is now an error. See N3 |
| L3 | T08 closed | noop FAIL, oracle PASS. T01, T02 and T05 are running |
| L7 | Closed | Refused before the first run, exit 5. Checked by reading |
| L9 | Closed | The README in `normal-mvs/` now describes the incident |
| L4, L5, L6, L8 | Left open | Acceptable. L4 is now in the README. I did not find L5, L6 or L8 recorded as limits in this commit; please add them if they are to count as recorded |

The blind test now checks code diffs less broadly than before. That follows from leaving code unchanged, and a separate assertion covers the documents. I do not count it as weakening.

## The blind trial
- The order was kept: batch made 01:06:42, four grades recorded, then the key opened (`log.txt`).
- Each grade went to the right run, and every flawed solution scored below its reference:

| Task | Flawed | Reference |
|---|---|---|
| T11 | 5/10 | 7/10 |
| T12 | 4/10 | 8/10 |

- The grader named the exact fault both times. (Detail left out.)
- All four grades are marked NOT BLIND. The reasons are the word-for-word equal pairs and the project notes in the grader's session.
- The trial shows that the grading discriminates and that the log is honest. It does not show that variants of real runs stay hidden.

## New findings, all low
- **N1. The rule "grader outside the project" is not yet tried.** The graded batch was made with the old layout. A second batch, `plan29-trial2`, exists without grades. Grade it in such a session, or say that it was not used.
- **N2. An unfinished run can leave the pass rate.** A run that times out before it uses a helper has `treatment_problems`, so `cells()` takes it out of the rate although it failed. That can make C and D look better. It is visible in "Not finished", but a run can be in both columns. Say so beside any comparison, or keep unfinished runs in the rate.
- **N3. An empty `lsof` answer loses the run's figures.** `kill_inside` is called while `record["agent"]` is being built (`evaluate.py`, `execute`). If it raises, the run is correctly an error, but seconds, tokens and cost are missing from `run.json`. `agent.stdout` is saved.
- **N4. Evidence of staging jobs now lands among that of the normal MVS.**
  - Cause: `build_programs` starts the compress from the main checkout (`evaluate.py:140`), and `MF_RESULTS` is no longer passed on.
  - Seen: compress jobs 740, 764 and 1972 of 01:35-01:36 are in `results/jobs/`. Their numbers do not fit the normal MVS, which was at 8269.
  - No safety effect: the record of an unfinished job lies in the lock folder of each copy (`inflight.py`).
- **N5. `validate` reports every ValueError as "refused", exit 5.** A broken `task.json` would look like a refusal too.

## What I ran
- `uv run scripts/qarun.py 3606df9 offline`: **PASS**, six checks. Evidence: `results/qa/3606df9-20270101-013546-offline`
- Reading: the whole diff, `results/plan29/`, the acceptance summary, the opened batch `plan29-demo` (log, batch file, grades) and the four `grade.json` files.

The working tree is clean. I changed nothing.

## What I did not verify
- The evaluation commands themselves (`variants`, `validate`, `blind`, `grade`, `unblind`, `report`): my Bash does not allow them.
- The results of T01, T02 and T05.
- The grader's scores one by one against the diffs. I compared the two named faults with the failed hidden cases only.
- The contents of `plan29-trial2`, apart from file names and its log. I did not open its key.
- I ran nothing on a staging copy.
