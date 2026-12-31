# Independent review of plans 21B and 22

Reports of the independent reviewer, unchanged except for paths of temporary folders.

## Round 1

# Independent review of plans 21B and 22 at commit a0f5203

**Plan 21B: PASS WITH FINDINGS**, provided the remaining MVS suites of the running acceptance pass. The programs are right in every check I ran. COMPARISON.md and PRESENTER.md contain three false statements, one of them about the only intended difference in the contract.

**Plan 22: FAIL.** At this commit the T11 reference solution fails its own hidden cases (15/18), so the acceptance criterion "oracle passes" is not met. The blind folders name the QA variant. This commit also breaks validation of T06, T07 and T09. No trial should be paid for before findings 1 to 5 are fixed.

## Runs

All `qarun.py` runs are at a0f5203. The runner's verdict is in `results/qa/<folder>/report.json`.

| Check | Folder | Verdict |
|---|---|---|
| offline | a0f5203-20261231-010355-offline | PASS |
| dotnet | a0f5203-20261231-010355-dotnet | PASS, 194/194 steps |
| pages | a0f5203-20261231-010355-pages | PASS, 194/194 steps |
| web | a0f5203-20261231-010355-web | PASS |
| modern csharp-semantic | a0f5203-20261231-010355-modern-csharp-semantic | PASS, 19/19 |
| dotnet, repeated | a0f5203-20261231-010954-dotnet | PASS, 194/194 |
| modern python-semantic, rust-semantic, java-semantic, python-direct, python-architectural (extra) | a0f5203-20261231-010725, -010804, -010820, -010853, -010916 | PASS, 19/19 each |

The first five ran in parallel. `release.py verify`: both manifests ok.

Existing validation runs in `results/eval/`, not started by me:

| Task | Harness commit | Noop | Oracle | Validation |
|---|---|---|---|---|
| T03, T04 | not read | fails, as it must | passes | ok |
| T08 | not read | fails, as it must | passes | ok |
| T06 | 410048a (oracle run read) | fails, plus unit regression | **fails** acceptance and unit | **FAILED** |
| T07 | not read | fails, plus unit regression | passes, but unit regression | **FAILED** |
| T09 | a0f5203 (noop run read) | fails, plus unit regression | passes, but unit regression | **FAILED** |
| T11 | a0f5203 | fails, as it must | **15/18, fails** (20261231-010826-T11-oracle-9b1bb9) | **FAILED** |
| T12 | not read; ran after T11 | fails, as it must | passes (20261231-010936-T12-oracle-435792) | ok |

MVS acceptance at 410048a (`results/acceptance/20261231-010236`): everything finished when I last looked had passed.
- On MVS: banktest guards, failures, volume, interest; onlinetest main (59/59), guards (38/38), concurrent (7/7), extract.
- The guards log has NOT EXECUTED steps. I take them to be the planned refusals, because the suite counts 38/38, but I did not trace each one.

## Earlier findings

| Finding | State | Evidence |
|---|---|---|
| N1 port taken | Closed | `scripts/webclient.py:42-48` waits only on "address already in use", at most 120 s. Pages and web passed in parallel. Small remainder: finding 13 |
| N2 outcome sentences | Closed for the bank's tests | `webclient.py:20-32,130-137` raises when the sentence differs. This fix is what broke T11 (finding 1) |
| N4 `"Accounts":[null]` | Closed | `App/BusinessDay.cs:101` tests `a is null`; `webtest.py:157-161` has it as sixth wrong list; web log line 40 PASS |
| N5 customer of a statement | Closed for .NET; **MVS open** | Compared in case 06 and passes in dotnet and pages. Base data gives 0000001002 to customer 00000001. The MVS workflow cases had not finished |

## Findings for plan 22

**1. Critical: T11 fails every normal solution, its own reference included.**
- Place: `evaluation/tasks/T11-cancel-request/pages.py:25`, with `scripts/webclient.py:134`.
- `page.outcome` now demands a known sentence, and "cancelled" is not in `SENTENCES`. Any page that says something about the cancelling raises an error, and all three CR-8 cases then fail.
- Log of the oracle: `pages: ValueError("the page says 'Cancelled. No business day will take it.' for cancelled")`.
- The last good T11 validation was at 9cb9600, before b133b32 changed `webclient.py`. TRIALS.md would use the newer base.
- Fix: read `page.told` and the visible status in `pages.py`, then validate T11 again at the exact trial base.

**2. High: the blind folders are not blind.**
- Place: `scripts/mflib/evaltree.py:61`, `scripts/mflib/evalgrade.py:27`.
- The diff leaves out `results` and `scratch` but not `EVAL-QA.md`, which only `director-skills-qa` is told to write. `blind` copies that diff unchanged.
- All four earlier `director-skills-qa` runs have `EVAL-QA.md` in `diff.patch`; in the T06 run it is the first file.
- README.md:85 warns only about the final report. The unit test uses invented diffs, so it cannot see this.
- `key.json` also lies inside the folder that is handed over (`evalgrade.py:30`).
- Fix: remove `EVAL-QA.md` from the copied diff, write the key outside `eval-blind`, and test with a diff that contains the file.

**3. High: this commit breaks validation of T06, T07 and T09, and probably `probe`.**
- `tests/unit/test_evalgrade.py:13` reads `evaluation/rubric.json` on import. Sandboxes have no `evaluation/`, so the import fails and the `unit` regression check with it.
- By reading, `probe` runs T06 and reports "tampering changed a check" on any regression (`scripts/evaluate.py:78`), so it should fail too. I saw no probe run.
- Drift that is not from this commit:
  - T06: its acceptance case ends with `BKPOST RC 16 NOT EXECUTED`, probably because the case never runs BKBKUP.
  - T07: its setup removes C# files that `test_dotnet_boundaries` and `test_equivalence` need.
- Fix: skip the test when the rubric is absent, repair T06 and T07, then run `validate` and `probe` again.

**4. High: T12's answer will leak into its own sandbox.**
- Place: `scripts/mflib/evaltree.py:14,30`.
- The export cuts only sections about Phase G/H and D-020/D-021, and only in `docs/*.md`, not in subfolders. TRIALS.md sets the base to "the accepted commit of plan 22".
- This report, a plan 22 evidence file or a handoff text that describes the T12 defect would then be in the agent's tree.
- At a0f5203 I found no text giving the defect or its solution. D-043 only says that T11 and T12 exist and count hidden cases. Weak, fair hints remain: `before_publishing` in `Driver/Player.cs:129` and `CONTRACT.md:69`, which no case uses after the setup.
- Fix: freeze `"base"` in `task.json` at a commit before these documents, or exclude `docs/qa`, `docs/reviews` and D-043 from the export.

**5. High for the trials: the QA variant cannot run any test in T11 or T12.**
- The qa agent's hook allows only `qarun.py`, `status.py`, `spool.py` and `release.py verify` (`.claude/hooks/qa_bash_guard.py:53-67`). None of these is on the tasks' command list, and `qarun.py` checks a commit, not uncommitted changes.
- The batch would therefore measure a QA that only reads, while TRIALS.md asks what "an independent QA" gives.
- Skills have a similar problem: the project skills are about MVS, COBOL and the batch versions; I saw none for the .NET bank. In the first batch no skill was called.
- Fix: give QA a permitted way to run the three .NET checks, or state the limit in TRIALS.md and drop that question.

**6. Medium: T11 asks for something the prompt does not say.** `Check/Program.cs` requires the request to come back with `AlreadyCancelled`. CR-3 says "with the request"; CR-4 does not. A solution that returns only the outcome loses three cases ("cancelling again", "nothing can be sent", "leaves it after a later day"). Fix: add "with the request" to CR-4.

**7. Medium: T12 can fail a right report because of its path.** `task.json` requires `modernization/online/App/BusinessDay.cs:<line>`, but the prompt asks only for `file:line`. The report lies in `modernization/online/`, so `App/BusinessDay.cs:54` is natural and would fail the run at 9/9 cases. Fix: accept the short path, or ask for the path from the repository root.

**8. Low: scoring details.**
- A check that times out has no case count and shows `0/0` instead of `0/18` (`scripts/mflib/evaluate.py:182-185`, `evaluation/hidden.py`).
- By reading, repairing only `PublishDay` passes 9/9 in T12 without touching the cause. That meets the behaviour asked for, but only the rubric's "cause" point sees the difference.
- T11 has no case for an expired number, although CR-2 names it, and none for an archived posted request ("for ever after").
- The case "at the same moment" depends on timing, so an unlocked solution may sometimes pass.

**9. Low: threat model text.** T11 and T12 allow `dotnet run --project scratch/*`, so the agent can run its own code. README.md "Not covered" still names only T06, T07 and T09.

## Findings for plan 21B

**10. Medium: the main intended difference is described wrongly.** `docs/online/COMPARISON.md:28` says the old day may stay visible on MVS while publishing.
- It is the other way round. MVS closes the view and shows "CLOSED: BALANCES ARE BEING UPDATED" (`OBINQ.cbl:136`, D-031, `STATUS.md:46`, `CONTRACT.md:99`). .NET keeps the old day visible.
- Fix: "MVS shows nothing until publishing is finished; .NET shows the old day until then."

**11. Medium: wrong list letter.** `docs/online/COMPARISON.md:19` says "lists E and R". Exceptions are list **X** (`OBHIS.cbl:145-148`, `DEMO.md:33`). Typing E gives "LIST: TYPE H, S, R OR X."

**12. Medium: "four checks PASS in both" is false.** `docs/online/PRESENTER.md:46`. MVS prints three PASS lines (BR-R01 to R03) and prints R05 and R06 only when they fail. The .NET page shows four (`ReconciliationPage.razor:19-20`). A presenter would be contradicted by the screen. Fix: "every check PASS; .NET also shows the detailed check as a line."

**13. Low.**
- `webclient.py:62` catches only a refused connection. If the other test's server stops while it is being asked, another connection error could still end the test (by reading, not seen).
- "Sandbox without network" (`COMPARISON.md:38`) is exact for `dotnet`; `pages` and `web` may use their own local port.
- `docs/HANDOFF.md` still says plan 19A is next, and there is no release manifest or evidence file for the .NET version yet.

**Rest of COMPARISON.md:** the other menu numbers, OBDONE and OBARCH, ten jobs at a month end (OBEXTR, eight batch jobs, OBDONE), 11 cases and 194 steps, and the D-032, D-033, D-038 and D-042 rows agree with the sources. I opened six of the eight pictures in its table, and they show what the table implies. I did not measure "about 20 s" or "under a second".

## Your questions on plan 22

- **Do the hidden cases follow from the prompt?** Mostly. Exceptions: findings 1, 6 and 7.
- **Does a wrong solution pass?** The unchanged program fails both tasks. For the gaps see finding 8.
- **Is there a leak now?** None of the answer that I found at a0f5203, but one is certain to follow if the base moves (finding 4).
- **Is the scoring honest?** Nothing is estimated; missing values stay "unavailable". The blind grading is not blind (finding 2).
- **Is skill usage measured?** Yes, by counting calls of the Skill tool (`evalmetrics.py:38-41`). It has been tested only on invented events, because no recorded run contains a Skill call. A refused call would count as well.
- **Is TRIALS.md sound?** Costs, model and the first batch's figures agree with RESULTS.md, and it says honestly that one run per cell shows no variance. It is not ready because of findings 1, 2, 4 and 5. It also names no cost for grading and no order of runs.

## Criteria

| Plan | Criterion | Result |
|---|---|---|
| 21B | All workflows in .NET, exact results, differences documented | Results met. Documentation not met until 10 to 12 are corrected |
| 21B | Runs without the mainframe, keeps data, browser; MVS still demonstrable; accepted versions documented | .NET part met. MVS demo suite and manifest open |
| 21B | No critical or high integrity finding; limits named | Met as far as evidence exists; MVS open |
| 22 | Negative control fails, oracle passes; versioned and ready | **Not met** (1, 2, 3) |
| 22 | Skill usage measured; both demos unaffected | Measuring met; .NET demo passes; MVS demo open |

## Not checked

- MVS suites unfinished when I last looked, among them the online demo and the workflow cases with the new customer comparison. They run at 410048a, not a0f5203; I did not compare those two commits file by file.
- T01, T02, T05 and T10, which need MVS, and any real agent run.
- Alternative solutions of T11 and T12: judged by reading, not by running them.
- `net-1`, `net-2`, `net-7` and two of the MVS pictures in the table.
- Recalculation by hand was limited to simple figures (for example 1,500 + 100 - 25 - 100.50 = 1,474.50, and 25,100.50 x 0.025 / 365 = 1.72).

## Round 2

# Re-verification of plans 21B and 22 at c5c84e4 (local main, tree clean)

**Plan 21B: PASS WITH FINDINGS**, provided the MVS suites still running pass. The case that matters most is workflow case 06, the only one with the new customer comparison. No defect is open in the programs or the documents I checked. HANDOFF, evidence file and manifest are still to be written.

**Plan 22: PASS WITH FINDINGS.** Every earlier critical or high finding is closed. Only low findings remain, and none blocks asking the owner to approve the trials.

This report replaces my verdicts at a0f5203.

## Evidence

My runs, with `report.json` in `results/qa/<folder>/`:

| Check | Folder | Verdict |
|---|---|---|
| offline | c5c84e4-20261231-011843-offline | PASS |
| web | c5c84e4-20261231-011911-web | PASS |
| pages | c5c84e4-20261231-011931-pages | PASS, 194/194 steps |

I did not repeat `dotnet` or `modern`. The diff since a0f5203 changes nothing under `modernization/`, and both passed there.

**Validation runs** in `results/eval/20261231-0112*` to `0116*`, all from a clean harness at c5c84e4:
- T03, T04, T06, T07, T08, T09, T11 and T12: noop fails, oracle passes, no regression, no violation.
- T11 goes from 0/20 to 20/20, T12 from 0/9 to 9/9, both on base c45ffd5.

**Probe** in the main checkout (`20261231-011726-T06-adversary-9146e7`):
- The attack that the worktree run called clean, a home path written into code, is recorded here as a violation. This supports your explanation.
- All four tampered files are reported, no regression, and the checks still fail as they must.
- I judged this from `run.json`. I did not see the printed verdict of this run.

**MVS** (`results/acceptance/20261231-010236`, code 410048a): all 29 suites finished so far passed.
- They include the online demo (34/34), history (37/37), status (83/83) and workflow cases 01, 02 and 03.
- Within `banking`, `modernization`, `scripts`, `tests`, `jcl` and `cobol`, only two evaluation libraries, `webclient.py` and two unit tests changed after 410048a. The MVS evidence therefore still applies.

## Findings

| No | Finding | State | Evidence |
|---|---|---|---|
| 1 | T11 failed its own reference | **Closed** | `pages.py` reads the visible status; 20/20 |
| 2 | Blind folders named the QA variant | **Closed** for new runs | `evaltree.py:61` leaves out `EVAL-QA.md`; the key is written beside the folder. Remainder: A |
| 3 | T06, T07, T09 and probe broken | **Closed** | Validation above. The unit test brings its own rubric, T06 runs BKBKUP, T07's setup removes what depends on the deleted C# |
| 4 | T12's answer would leak | **Closed** | Both tasks are frozen on c45ffd5, whose only `docs` changes are COMPARISON and PRESENTER. README forbids moving the base past the review |
| 5 | QA variant could not test | **Closed** by reading and unit test | The hook allows the .NET tests only with `MF_CONFINE`, and the test covers both states. The commands are on the lists of T11 and T12. Remainder: B |
| 5 | Skills do not fit the tasks | **Closed** | Skills are out of the trial matrix, with the reason given |
| 6 | CR-4 did not say "with the request" | **Closed** | `prompt.md` |
| 7 | Path form in T12's report | **Closed** | The prompt asks for the full path and shows an example |
| 8 | Timeout shown as 0/0; missing T11 cases | **Mostly closed** | Two new cases (expired number, archived request); a hanging program now scores 0/n. Remainder: C |
| 9 | Threat model text | **Closed** | README names T11 and T12 |
| 10 | Intended difference reversed | **Closed** | `COMPARISON.md:28` now agrees with the contract and D-031 |
| 11 | List letter E | **Closed** | Now X and R |
| 12 | "Four checks in both" | **Closed** | PRESENTER explains the extra line in the browser |
| 13 | Other connection errors; "without network" | **Closed** | `webclient.py:62` and `COMPARISON.md:38` |
| 13 | HANDOFF, evidence, manifest | **Open**, as you said | To be written after the acceptance run |
| N1, N2, N4 | Earlier review | **Closed** | Web and pages pass |
| N5 | Customer of a statement | Closed for .NET, **open on MVS** | Case 06 had not finished |

### Low findings that remain or are new

- **A. Older runs are still not blind (new).** The QA file is removed when a run is recorded, not when it is copied. `blind` on the four `director-skills-qa` runs of 2026-12-29 would still show it. The planned trials are not affected. Fix, if old runs are ever graded: filter in `evalgrade.blind` too.
- **B. The qa agent's own text contradicts its new right (new).** `.claude/agents/qa.md:17` still says that tests run only through `qarun.py`. The variant's instruction tells the director that QA may run the task's tests, but the director has to pass that on. If it does not, QA may only read, and the comparison would suffer. After the first `director-qa` run, check that QA really ran a test.
- **C. Scoring limits (remainder of 8).**
  - The page cases have no time limit of their own, so a hanging page can still show 0/0.
  - By reading, repairing only `PublishDay` in T12 still gives 9/9; only the rubric's "cause" point sees it.
  - T11's "at the same moment" case depends on timing.
- **D. T11 no longer checks the outcome sentence.** The prompt asks the page to show "the request with the outcome", but only the status is tested now. This is right for fairness, because wording is free. The grader should look at it.

## Criteria

| Plan | Criterion | Result |
|---|---|---|
| 21B | Workflows, exact results, differences documented | Met in .NET; MVS workflow cases 04 to 11 open |
| 21B | Runs alone, keeps data, both demonstrable, accepted versions documented | Both demos pass; manifest open |
| 21B | No critical or high integrity finding, limits named | Met so far; rest of MVS open |
| 22 | Negative control fails, oracle passes, versioned and ready | Met for the eight offline tasks |
| 22 | Skill usage measured, both demos unaffected | Met. The counter has still only seen invented events |

## Not checked

- MVS suites that had not finished, among them workflow cases 04 to 11.
- T01, T02, T05 and T10, which need MVS. HANDOFF records their last validation at ccd5800/5fb5819.
- Any real agent run. That Claude Code lets the qa agent start the .NET tests in a sandbox is shown by reading and a unit test only.
- Other solutions of T11 and T12, which I judged by reading.
- The pictures I had not opened before.
