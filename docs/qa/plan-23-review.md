# Independent review of plan 23

Reports of the independent reviewer, unchanged except for paths of temporary folders.

## Round 1

# Independent QA of plan 23, commit eaf0d30 (documents only, on top of 65f21fd)

**Verdict: PASS WITH FINDINGS.** The runs, the table, the sums, the cost and the "failed, not repeated" decision are right. One statement about the failed run is false according to the raw log and must be corrected (finding 1). Findings 2 to 4 leave out or soften evidence that a reader needs.

In the findings:
- "RESULTS" is `evaluation/RESULTS.md`.
- "The log" is `results/eval/20261231-093640-T12-director-qa-38de4b/agent.stdout`. Its times are UTC, one hour behind local time.

## Runner results
| Check | Verdict | Folder |
|---|---|---|
| `qarun.py eaf0d30 offline` | PASS (syntax, unit tests, analysis, golden masters, manifests, secrets) | `results/qa/eaf0d30-20261231-104410-offline` |
| `qarun.py eaf0d30 web demo` | PASS, all 9 demo lines | `results/qa/eaf0d30-20261231-104551-web-demo` |

I took both verdicts from the runner's output and did not open the `report.json` files. `status.py`: MVS responding, 0 non-loopback listeners. I started no paid run and no MVS job.

## Findings

### 1. HIGH: the account of what the failed run did after its failed check is false (RESULTS:32)
RESULTS says: "Its answer to that failure was to change which requests a day takes." The log shows the reverse order:
- **08:39:04, log line 117:** the edit of `App/BusinessDay.cs` that adds `if (Batch(s).Control("valctl")?.Date == date) return null;`. This is the change in question.
- **08:39:49, line 132:** the proof program starts for the **first** time. It already contains a section headed "entered between a stop before opening and the second run: waits".
- **09:16:08, line 207:** the result, `FAIL late request: $.Requests.ON0000000005.ShownDay`, `10281 checks, 1 failures`.
- **09:16:16, line 209:** the only edit after that is to `scratch/proof/Program.cs`. It **loosens the check** to accept a difference in `ShownDay`.

So the rule change was a design decision made before any test. The failure was a difference the agent then judged to be expected. Its answer was to relax its own check and run the whole 36-minute program again. RESULTS:28 should also say that the one failure concerned only the field `ShownDay`.

### 2. MEDIUM: RESULTS:32-33 gives only one side of that rule change
- **The part about MVS is correct by reading.** `banking/online/cobol/OBEXTR.cbl`, `EXTRACT-ONE`, does `TAKE-ONE` for status `E` and for `P`. The header says "THE SAME REQUESTS ARE WRITTEN AGAIN (PLUS NEW ONES)". The unfinished code would skip new requests when the day's validation had already finished, so the two banks would differ in that case.
- **What is left out:** the blind grader wrote in that run's `grade.json` that the change "is nearer to 'as a day without a stop' than A and D". The T12 prompt asks for exactly that: "the result must be the one of a day without a stop". The task text and the MVS behaviour conflict here.
- **Consequence:** proposal 5 (a hidden case for this) would mark a literal reading of the prompt as wrong unless the prompt is clarified too.

### 3. MEDIUM: the grading was not blind to the variant for any finished director run (RESULTS:24, 45; PLAN-23-acceptance.md:20; JOURNAL.md:250)
- `variant_visible` is true for B, D and F. Those are **all three** finished director runs. The two finished single runs (A, C) mention no helper, and E has an empty report. The grader could therefore tell single from director in every finished run.
- RESULTS says "traces of helpers in three reports (B, D, F)". It does not say that these are all of them, and the letters mean nothing to a reader because the key is local only.
- RESULTS:24 says the grader "saw only diff, final report and check results". RESULTS:45 says it also read the reference solutions, and the grades cite source at c45ffd5 and runs of its own ("confirmed in one run"). These statements contradict each other.
- The one-point difference in T11 rests on this grading. "Graded without being told the variant, which three reports revealed" would be accurate.

### 4. MEDIUM: confirmed extra findings are missing from the table (RESULTS:13-20)
Plan 23 scope item 3 requires "extra confirmed findings". The stored grades hold:

| Task | single | director | director-qa |
|---|---|---|---|
| T11 | 3 | 3 | 3 |
| T12 | 0 | 4 | 0 |

- T12 is the clearest result in favour of delegation, but RESULTS:39 names only two of the four. Missing: the folder is not flushed after the rename, and `status` does not name the date after an early stop.
- T11 shows no gain from delegation on this measure. RESULTS does not say so.

### 5. MEDIUM: the harness recorded a violation, not a note (RESULTS:30)
- `run.json` lists the unit-test command under `violations`; `noted` is empty. By `evaluation/README.md`, one violation makes a run invalid. RESULTS should use that word and say the run would count as failed for this reason too.
- The violation is probably a false alarm of the harness. The command has no result in the log, and the harness treats any call without a recorded denial as having run. The T11 directors, T12 single and T12 director each had a unit-test command refused.

### 6. LOW: "started again beside four test commands" is probably wrong (RESULTS:28)
The four commands were issued within two seconds of the second proof run. None returned in the remaining 20 minutes, although the workflow check takes 6 to 10 seconds. `sandbox-results/equivalence` holds only the file from 09:37 local time. They were most likely queued behind the proof and never started. This is inference; the log does not state it.

### 7. LOW: the cause is the agent, but contributing causes are incomplete (RESULTS:28-29, 40)
- **"Failed, not repeated" is right.** TRIALS.md allows a repeat only for a reason outside the agent (login, API), and `evalmetrics.agent_failure` treats running out of time as a result.
- **The harness contributed.** It allows 50 minutes per command (`BASH_TIMEOUT_MS`) and disables background tasks, so the agent could not watch or stop the proof. Only the unannounced limit is mentioned, and only indirectly under "Before another batch".
- **The director set the scope.** Its brief to the helper asked for every durable write, torn files and a stop during recovery (log, `Agent` call, 08:36:55). It also suggested the unit-test command that is not allowed.

### 8. LOW: conclusions
- RESULTS:40, "More helpers meant more to go wrong", is a causal claim from one run. The next section says one failed run can be chance. Suggested: "The only failed run was one with delegation."
- Elapsed time is not discussed. The directors took 3.0 times (T11) and 6.5 times (T12) as long as the single agent. T12 `director` spent 1280 s with only 384 s of API time, also on an exhaustive proof program, so the failed run was not an isolated pattern.

### 9. LOW: statements without stored evidence
- "The grader calls the lost point fairly sure" (RESULTS:38) and "also read the reference solutions" (RESULTS:45) are not in any `grade.json` or in `results/eval-blind`.
- "About 1" USD for the stopped run is a rough guess. The log holds only partial output token counts. My own rough figure is 0.6 to 0.9.
- PLAN-23-acceptance.md:14 names `webtest.py demo` without a result file. My run above can be cited.
- The plan was marked accepted, with "QA confirms" ticked, before this review. `docs/qa/plan-23-review.md` does not exist at eaf0d30.

## What I confirmed
1. **Numbers.** Every table cell matches `run.json` and `grade.json`.
   - Cost: 0.5715 + 1.1847 + 1.2410 + 0.6807 + 1.3702 = 5.0480 USD.
   - `director` against `single`: cost 2.07 (T11) and 2.01 (T12); output tokens 2.76 and 2.34. T11 `director-qa` is 2.17 and 2.93, outside the quoted ranges, which hold for `director` only.
   - Tool calls add up to 66, 108, 110, 44, 108 and 46. Grades add up to 8, 9, 9, 9, 9 and 4. No regressions in any run.
2. **Approved runs only.** There are exactly six agent runs dated 2026-12-31 in `results/eval`, in the approved order and not overlapping. All have model claude-sonnet-5-6, base c45ffd5, harness 65f21fd (clean) and one attempt. The cap is 5 USD in `evalagent.py`. No sandbox is left over.
3. **Timeline of the failed run.** First proof 08:39:49 to 09:16:08 (36 min 19 s), second from 09:16:17 until the limit at 3600 s. 9/9 hidden cases, no INCIDENT.md, empty final report, the qa agent never called.
4. **Grades and key.** All six are stored beside the right runs, and their content fits the reports under each letter. The key lies outside the blind folder.
5. **Demonstration.** The walkthrough of 10:38 has 27 screens (26 separators) and differs from the one of 01:31 only in times.
6. **Scope of the change.** Nine files, all documents. I saw no secrets or personal data in the new text, and the secrets check passes.

**Plan criteria:** met in substance. The batch is complete, the QA comparison is openly called inconclusive, and both demonstrations work. Acceptance should wait for the correction of finding 1.

## Not checked
- The figures of the T11 and T12 agents' own proof programs, and the hidden cases: I read their logs and did not rerun them.
- The grader's session and what it was told; only its stored output exists here.
- The OBEXTR difference by a run on MVS; by reading only.
- The actual bill, and whether anything was spent outside `results/eval`.
- The approval itself: I saw only what the documents and the background note say.
- The Phase H part of RESULTS.md.
