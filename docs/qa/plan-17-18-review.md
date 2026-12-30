# Plans 17 and 18: independent QA review

Reports of the independent reviewer, unchanged except for paths of temporary folders and an invented example password, masked for the secret check.

## Round 1

**QA of plans 17 (875e67f) and 18 (41c3fbf), 30 Dec 2026**

Not run by me: `qarun.py ... offline` and `release.py verify`. My session has main's older guard, which blocks both; I did not work around it. I ran unit tests directly in the worktrees: p17 161 OK, p18 167 OK, including the sandbox attack tests. Bypasses below come from reading code; I executed none.

## Plan 17: PASS WITH FINDINGS

**Acceptance criteria**
- Exact source identified, checksums verified, corruption and secrets detected: **partly met.** Tests catch changed, missing and extra golden reports, edited fixture hashes, an unknown commit and five secret kinds. Gaps: 1-4.
- Local runner and honest scope: **met.** README separates "you ran it" from "recorded", and says manifests are unsigned and no CI is enabled. Confined offline log for 5ac62b5: all six checks ok.
- No real manifest exists yet: open.

**Findings**
1. **Medium, release.py:23, payroll jobs are lost.** `JOB` matches `JOB x (JES2 job n) -> ...`, but `regress.py` prints `PASS payroll/basic job=4001`. In acceptance run 20261230-183031 the payroll log has 0 matching lines, so its manifest entry would be `jobs: []`, contradicting README. Fix before the real manifest.
2. **Medium, release.py:57, a partial run can become a release.** `create` checks only the exits of recorded suites. `summary.json` has no planned count, so `acceptance.py --only daily` gives a valid one-suite manifest. `verify` also accepts empty `suites` or a verdict of "FAIL".
3. **Medium, release.py:74-86, verify proves less than its docstring says.** It compares the manifest with the same commit's Git content, so it only detects manifest edits.
   - Changing `commit` to another ancestor with identical fixtures passes. 5d49698 to 41c3fbf differs only in OBOPS.cbl, onlinetest.py and DECISIONS.md.
   - Edited job RCs, log hashes, environment or open findings also pass. "Not signed" covers this in README; the docstring does not.
   - Later changes to `tests/banking`, `tests/online` or `tests/cases` at HEAD are not reported.
4. **Medium, offline.py:23, a deleted golden manifest is invisible.** The loop starts from `*/manifest.json`. Delete `tests/golden/daily/manifest.json` and that folder is skipped; `golden.compare` then returns None ("none"), not a failure. Contradicts the docstring at line 21. Report and manifest changed together also pass.
5. **Low, secrets.py:7-8.** Misses quoted values under 8 characters (MVS passwords are at most 8), values with special characters, unquoted `API_KEY=...`, and JCL not at line start. Git history is not scanned.
6. **Low, release.py:47.** Hercules and Python versions are read at `create`, not from the test run; MVS and KICKS are constants.

**.NET gate: PASS.** No diff under cobol, banking, modernization or the fixture folders from fd6ac1e to 41c3fbf. Carry-forward (fixture checksums) is implemented; the first manifest is open.

## Plan 18: FAIL until finding 1 is fixed

The runner is sound; the guard in front of it is not.

**Acceptance criteria**
- Clean snapshot, separate evidence, mutation refused or detected: **met for the runner.** Nine write attacks refused; five kinds of change detected.
- Live checks leave the accepted deployment alone: **met by design**; only shifted ports are allowed.
- No unsupported isolation claim: **not met** (1-3).
- Demo and existing suites: **open.** `online demo` was 32/34, FAIL.

**MVS evidence (5d49698, copy c).** `qarun.py` is byte-identical to 41c3fbf (sha256 d972a636...), matching `runner_sha256`.
- `bank daily`: PASS, jobs 2370-2381, reports and golden match.
- `regress payroll`: PASS 6/6, jobs 2382-2387. IEFACTRT: compile RC 4, all other steps 0. RBASIC warnings are IKF4072I and IKF5011I, the known kinds.
- C#, Java and Rust semantic versions: 19/19 each, confined, at 7c8a7a3.

**Findings**
1. **High, qa_bash_guard.py:17,24, the guard can be bypassed.** RUNBOOK:233 ("no other way to run a program") and D-039 are therefore false. The regexes are inherited, but this plan relies on them.
   - A single `&` is not split: `cat x & uv run scripts/submit.py y.jcl` passes and reaches the **normal MVS**.
   - `<(command)` is not blocked.
   - `1>` is exempt from the redirection rule: `echo x 1> tests/.../expected.txt` passes.
   - `sort -o FILE`, `uniq IN OUT` and `git diff --output=FILE` write files.
   - `cd DIR; uv run scripts/status.py` runs that folder's script.
   - None of these is in test_qa_guard.py.
2. **Medium, qarun.py:79-84, network confinement is not proven before a run.** `sandbox_works` tests only file writes, yet RUNBOOK:236-237 says both are proven. The `profile` docstring records that earlier network rules sometimes leaked. If macOS changes that rule, the run does not fail closed.
3. **Medium, qarun.py:59, `(allow default)` leaves unlisted routes.**
   - Signals are not denied, so a check could kill the normal Hercules.
   - Mach services stay open. Asking LaunchServices to open a URL, plus the admitted Keychain read, could send data out. "Neither the internet nor the normal MVS can be reached" holds only for direct connections.
   - All of `/dev` is writable, including the user's terminals.
   - Copy c has `DIAG8CMD ENABLE` (conf/tk5.cnf:25). Whether a job can reach the host through its unconfined Hercules is untested and unlisted.
4. **Low, release.py:24.** Scope item 4 wants snapshot and runner versions in release evidence; the manifest has no such field.
5. **Low, qarun.py:43.** `source_sha256` includes `.git`, so it is not reproducible: four runs of 5ac62b5 gave four values. It works only as a before/after check. `runner_sha256` omits staging.py and config.py, which set the ports.

**.NET gate: PASS.** No rule, contract or fixture change. The final accepted baseline is open.

## Not checked
Live sandbox escapes, Keychain access, the normal MVS, c3270, the Python versions in confined runs at the final commit, plan 15's OBOPS fix, and hand recalculation of bank or payroll figures (unchanged by these plans).

## Round 2

**QA round 2: plans 17 (0d7ff6d) and 18 (306725d), 30 Dec 2026**

Run by me: p17 unit tests, 165 OK; p18 `test_qarun`, `test_release` and `test_qa_guard`, 21 OK. My session still has the old guard, so I could not run `qarun.py`, `release.py verify` or feed the new hook. New-guard results come from tracing its code. I confirmed the shell and tool behaviour behind two bypasses with harmless commands (echo, `/dev/null`, `/dev/stdout`).

## Plan 17: PASS WITH FINDINGS

**Round 1 findings**
- Fixed: payroll jobs, partial runs, missing golden manifest, environment taken from the run.
- Fixed in `verify`: empty suites and a non-PASS verdict.
- Its limits on edited RCs, log checksums and commit are now stated honestly.

**Remaining**
1. **Medium, secrets.py:8, regression.** In `\b(?:USER=\w+,|//.*[, ])PASSWORD=`, `\b` before `//` cannot match at the start of a line. These now pass, and round 1 caught them:
   - `//X JOB (A),'B',CLASS=A,PASSWORD=******`
   - a continuation card `//   PASSWORD=******`
   - `USER=HERC02,CLASS=A,PASSWORD=...`

   The test sample has `USER=` directly before `PASSWORD=`, so it misses this. Fix before the real manifest.
2. **Low, release.py `create`, `--qa-run` is unchecked.** A report for another commit, or with verdict FAIL or INVALID, is recorded without refusal, and `verify` ignores it. `create` also writes a manifest for `--verdict FAIL`; only `verify` rejects it.
3. **Low, release.py `problems`.** Deleting one failed or inconvenient suite from a manifest still verifies, because only an empty list is rejected. README's list of limits omits this.

**Acceptance criteria:** source identity, checksums and golden corruption met; secret detection met except finding 1; local runner and honest scope met. The first real manifest is open.

**.NET gate: PASS.** No diff from a886a70 to 306725d under cobol, banking, modernization, requirements or fixture folders.

## Plan 18: FAIL, for the guard only

The parser is far better, and every round 1 bypass is closed. Three new ones remain, so RUNBOOK:239 ("no other way to run a program") and :244 are still false.

1. **High, qa_bash_guard.py `commands()`, `#` comments: any command runs.** The guard treats `#` as text; the shell starts a comment.
   ```
   echo a # '
   uv run scripts/submit.py y.jcl #'
   ```
   The guard sees one `echo` with a quoted string. The shell runs the second line, which could reach the **normal MVS**. I confirmed the shell half: with `echo SECOND-COMMAND-RAN` as line two, it ran. Fix: refuse `#` outside quotes.
2. **High, `reader_ok` "uniq": writes any file.** `-` is counted as an option, so `echo x | uniq - tests/online/EXPECTED.md` has "one" operand and passes. `uniq -- - FILE` too. Confirmed: `uniq - /dev/null` printed nothing, `uniq - /dev/stdout` printed the line. This can change expected results. Fix: allow no operand, or count `-`.
3. **Medium, `PRINT`/`ADDRESS`: sed can write.** `/[^/]*/` ignores escaped slashes. The guard reads `sed -n '/\/,/w x/p' README.md` as two addresses and `p`; sed reads the regex `\/,` and then `w x/p`. With a newline and `#` inside the second address, a file in the current folder, such as CLAUDE.md, looks reachable. Not run. Fix: exclude backslash and newline from addresses.
4. **Low, `git -C DIR`.** Git obeys that folder's `.git/config` (`core.fsmonitor`, `diff.external`). A repository planted in a check's output folder could run a program outside the sandbox if QA runs git there.

None of the four is in test_qa_guard.py.

**Runner (qarun.py): sound.** Fixed and tested:
- The network probe fails closed when the network rule is removed.
- Signals to outside processes, launchd jobs and Apple events are refused.
- `/dev` is limited to three devices.
- `source_sha256` is reproducible: five runs of 60689f1 gave the same value.
- `runner_sha256` now covers staging.py and config.py.
- DIAG8 is listed as untested.

**Confined evidence**

| Commit | Checks | Result |
|---|---|---|
| 60689f1 | offline; C#, Java, Rust, Python semantic | all PASS |
| 41c3fbf | `online demo`, copy c | PASS, 34/34 |

5. **Medium, open: no confined run of the final runner exists.** 60689f1 lacks `(deny job-creation)`. The `online demo` pass used the round 1 runner (d972a636...), before macOS services were restricted, so I found no MVS check under the new profile. After the guard fix, run `offline`, one `modern` and one MVS check at the final commit.

**Acceptance criteria:** clean snapshot, separate evidence and mutation handling met for the runner. "No unsupported claim" not met (1-3). Demo passed at 41c3fbf; the final commit is open.

**.NET gate: PASS.** No rule, contract or fixture change. The final accepted baseline is open.

## Not checked
- The new hook as a running process.
- Live sandbox escapes beyond the unit tests, DIAG8, and whether a check can change the Keychain.
- The normal MVS, c3270 and the test run now in progress.
- The plan 11-16 changes underneath these branches.
- Hand recalculation of banking or payroll figures.

## Round 3

**QA round 3: plans 17 (f6fdce6) and 18 (a7566f3), 30 Dec 2026**

I ran the unit tests in both trees: p17 166 OK, p18g 175 OK. My session still has the old guard, so I could not run `qarun.py`, `offline.py` or `release.py verify`. Verdicts on the new guard come from tracing its code. I confirmed tool behaviour with harmless commands.

## Plan 17: PASS

All three round 2 findings are fixed:
- **secrets.py:8:** the pattern now matches all three of my examples, and each is a test.
- **release.py `create`:** refuses a review verdict or QA run that is not PASS, and a QA run of another commit. Tests cover all three.
- **release.py `problems`:** also checks the QA runs. This branch has no test of its own (low).
- **README:** names a removed suite as a limit.

**Acceptance criteria**
- Exact source and checksums, golden corruption and secrets detected: met, by code and unit tests.
- Local runner and honest scope: met in code.

**Depends on the open runs**
- The confined `offline` run at a7566f3. It must also show that the wider password pattern gives no false alarm on the tracked files; the unit tests do not check that.
- The first real manifest, after final acceptance.

**.NET gate: PASS.** No diff from e358efb to a7566f3 under cobol, banking, modernization, requirements or fixture folders.

## Plan 18: FAIL, for one remaining way to delete files

The four round 2 findings are fixed as far as reported: `#`, `uniq`, `sed`, and `git -C` for the normal spelling of the folder. I found no remaining way to start an arbitrary program or overwrite a file, apart from the planted-repository case in finding 2.

1. **High, qa_bash_guard.py `reader_ok`, case "find": `-rm` deletes files.** In this Bash tool, `find` is not Apple's program but bfs 4.1.1 (shown by `find /dev/null -maxdepth 0 -version`). bfs accepts `-rm`, which its documentation gives as another name for `-delete`. The guard blocks `-delete`, `-exec`, `-ok`, `-fprint` and `-fls`, but not `-rm`.
   - **Failure:** `find tests/golden -name '*.txt' -rm` passes the guard and would delete the golden reports. The same works on evidence or source.
   - **Evidence:** `find /dev/null -maxdepth 0 -false -rm` was accepted with rc 0; `-false` meant nothing could be deleted. The control `-nosuchaction` gave "Unknown argument", rc 1. I did not run a real deletion.
   - **Fix:** allow a named list of tests for `find` (`-name`, `-path`, `-type`, `-newer`, `-maxdepth`, `-size`, `-print` and similar) instead of blocking bad ones. This is the only reader where a list of forbidden actions met a different program than expected. Add the case to test_qa_guard.py.
2. **Low, `tree_ok`: the `results` check is case-sensitive, the disk is not.** `ls -d .../mainframe-lab/RESULTS/qa` finds the folder, so by my reading `git -C RESULTS/qa/X/output log` passes. It matters only if a check planted a repository there. Fix: compare in lower case.

**Runner.** qarun.py, staging.py and config.py are unchanged since round 2. Their combined checksum is 91e191b5c7ff7bea132d02cc10bfca0a0cbb3faddd4002a924dcf4b0d85c46fc. The three coming reports should show exactly this as `runner_sha256`, provided the guard fix does not touch those files.

**Acceptance criteria**
- Clean snapshot, separate evidence, mutation refused or detected: met for the runner. Not met for the QA agent's own commands until finding 1 is fixed.
- No unsupported claim: RUNBOOK's statement about running programs now holds, except for finding 2. The qa.md statement that Bash is restricted to "plain read-only commands" is false until finding 1 is fixed.
- Demo and existing suites: open at the final commit. The last confined demo was 34/34 at 41c3fbf, with the older runner.

**Depends on the open runs**
- `offline`, one `modern` and one MVS check, all PASS at the final commit, with the source unchanged. The MVS check matters most: I have seen no MVS run under the restricted macOS services.
- If the guard fix makes a new commit, the runs should name that commit. `release.py create` refuses QA runs of another commit than the acceptance run.

**What changes the verdict:** finding 1 fixed with a test, plus those three reports. If finding 2 stays open, I would then expect PASS WITH FINDINGS.

**.NET gate: PASS.** No rule, contract or fixture change. The final accepted baseline is open.

## Not checked
- The new hook as a running process.
- `find`, `grep` and `sort` options beyond those I know; I had no manual pages available.
- Live sandbox escapes beyond the unit tests, DIAG8, and changes to the Keychain by a check.
- The normal MVS, c3270, and the plan 15 and 16 changes underneath, including the new month-end balances in tests/online/status.json.
- Hand recalculation of banking or payroll figures.

## Round 4

**QA round 4: plan 18 guard at 6b8d124, 30 Dec 2026**

## Verdict
- **Guard: PASS.** Both round 3 findings are fixed, and I found no remaining way to write a file or start a program outside `qarun.py`.
- **Plan 18: open until the three confined runs are in.** It becomes **PASS WITH FINDINGS** (low ones only) if they meet the conditions below.

Basis: I read the whole guard and compared it with how zsh and the installed tools behave. Unit tests in p18g: 175 OK, including the 4 guard tests. My session still has the old guard, so I have not seen the new hook run as a process.

## Round 3 findings
- **`find -rm`: fixed.** Every word starting with `-` must be in `FIND`, which contains only tests and `-print`/`-print0`. `-rm`, `-exec+` and `-fprintf` are now tests.
- **`git -C RESULTS/...`: fixed.** "results" is searched in lower case in both the given and the resolved path. Tested.

## Options with allow lists
- **grep** (here ugrep 7.8.4): only simple matching options pass, plus `--include=`, `--exclude=` and `--exclude-dir=`. `-Q`, `-@`, `-f`, `-z`, `--filter`, `--pager` and `--config` are refused.
- **sort** (Apple 2.3): `-o`, `-T` and every long option are refused, also inside groups such as `-no` or `-k1o`. `-to` passes, but means "separator o", so it is harmless.

## Readers without an option rule
None of these gave a way to write or run anything:

| Reader | Basis |
|---|---|
| `shasum` | Source read (/usr/bin/shasum and Digest/SHA.pm). It opens names with `sysopen`, so a name like `cmd\|` is not executed, and it has no option that writes. |
| `ls`, `stat` | Option lists read from their usage text. They only change what is displayed. |
| `diff` (Apple) | From knowledge: no output-file option. `-l` starts the system's own `pr`, not a chosen program. |
| `cat`, `head`, `tail`, `wc`, `cmp`, `cut`, `od`, `echo` | From knowledge: they write only to standard output. `tail -f` can hang, but harms nothing. |

## Remaining findings, all low
1. **These readers are safe because of the tools installed today.** `find` already turned out to be a different program than expected. If an update replaces `diff` or `cat` in the same way, nothing in the guard would notice. A short option list per reader would remove this dependency.
2. **`git` still uses a list of forbidden options** (`--ou`, `--ext`, `--textconv`). I know of no other option of the seven allowed subcommands that writes a chosen file or starts a chosen program. An allow list would be consistent with the other tools.
3. **Some harmless commands are refused:** `find -mmin -5` (the value starts with `-`), `grep -- -x a`, `uniq -f 1`. This is the safe direction, but could be noted in qa.md.

RUNBOOK:239 ("no other way to run a program") and the "plain read-only commands" text in qa.md now agree with what I found.

## Conditions for PASS WITH FINDINGS
- Three reports, `offline`, one `modern` and one check on MVS, each with verdict PASS and exit 0.
- `commit` is the full hash of 6b8d124 in all three.
- `runner_sha256` is `91e191b5c7ff7bea132d02cc10bfca0a0cbb3faddd4002a924dcf4b0d85c46fc`. I recomputed it at 6b8d124; it is unchanged.
- `source_sha256` is the same in all three.
- The MVS log shows real jobs with their return codes, no unexpected abend and no IKF9xx. This run matters most: I have seen no MVS check under the restricted macOS services.

A FAIL or INVALID report keeps the plan open until its cause is known. A new commit needs new runs. The `offline` run also settles the open point of plan 17: that the wider password pattern gives no false alarm on the tracked files.

## Acceptance criteria
- Clean snapshot, separate evidence, mutation refused or detected: met in code and unit tests; the final runs must confirm it.
- No unsupported isolation claim: met. RUNBOOK lists the limits, including Keychain reading and DIAG8.
- Demo and existing suites: open at this commit. The last confined demo was 34/34 at 41c3fbf, with the older runner. If the MVS check is not `online demo`, the final acceptance run must cover it.

**.NET gate: PASS.** No diff from e358efb to 6b8d124 under cobol, banking, modernization, requirements or fixture folders. The final accepted baseline is open.

## Not checked
- Aliases or functions in the user's shell profile that could replace one of the readers.
- Live sandbox escapes beyond the unit tests, DIAG8, and changes to the Keychain by a check.
- The normal MVS, c3270, and the test run now in progress.
- The plan 11-16 changes underneath, and hand recalculation of banking or payroll figures.

## Round 5

**Final QA verdict, plans 17 and 18, 30 Dec 2026. Tested commit: 6b8d1241771fe244f06d8c81fc527a7191986438**

| Plan | Verdict | .NET gate |
|---|---|---|
| 17 | **PASS**; first real release manifest still to be made | **PASS** |
| 18 | **PASS WITH FINDINGS** (low only) | **PASS** |

## My conditions: all met

| Confined run | Result |
|---|---|
| `offline` (-205747) | PASS, exit 0, all six checks ok |
| `modern csharp-semantic` (-205809) | PASS, exit 0, 19/19 cases, 17 golden matches |
| `online demo`, copy b (-205834) | PASS, exit 0, 34/34 checks |

- All three name the full commit above and the same `source_sha256` (f4c01eeb...).
- `runner_sha256` is 91e191b5... in all three. I recomputed it from the tree; it matches.
- I recomputed the three log checksums; they match the reports.
- MVS evidence of the demo: 36 jobs between 5395 and 5434, all OK with max RC 0. The saved job output has 174 step return codes, all 0000. My search found no abend, IKF9xx or NOT EXECUTED. This is the first MVS check I have seen under the restricted macOS services.

**Other evidence at this commit**
- **Full suite (20261230-203609):** 39 of 39 suites exit 0. Every MVS suite log names its jobs. The `Traceback` in the unit test log is not a failure: that log ends with 175 OK.
- **Recovery (r18f.log):** nine scenarios, 117/117 checks. The one JCL error in it is expected (OBPENDX without PENDING).
- **Demonstration (smoke18f.log):** 27 screens as expected, on staging copy a.

## Acceptance criteria
- **Plan 17:** source identity, checksums, and detection of a corrupted golden file and of secrets: met. Local offline runner and honest scope: met. The `offline` run settles my open point: the wider password pattern gives no false alarm on the tracked files.
- **Plan 18:** clean snapshot, separate evidence, mutation refused or detected: met. No unsupported isolation claim: met. Demo and existing suites: met.

**.NET gate, both plans:** no diff from e358efb to 6b8d124 under cobol, banking, modernization, requirements or fixture folders. All six modern versions pass in the full suite.

## Remaining findings, all low
1. **Plan 17, open step:** `docs/releases` holds only README.md. Make the manifest from acceptance run 20261230-203609 and these three QA runs, then run `release.py verify`. Commit 6b8d124 must stay in the branch history: after a rebase or squash, `verify` reports the manifest as WRONG.
2. **Plan 17:** the QA-run check inside `verify` has no test of its own; only the one in `create` has.
3. **Plan 18:** cat, head, tail, ls, wc, diff, cmp, shasum, cut, stat, od and echo have no option rule. They are safe with the tools installed today. If an update replaces one, as happened with `find`, the guard would not notice.
4. **Plan 18:** `git` still uses a list of forbidden options instead of an allow list.
5. **Plan 18:** some harmless commands are refused, such as `find -mmin -5`. This is the safe direction; a line in qa.md would help.

Limits already stated in RUNBOOK, not findings: a check can read the Keychain, and a program on the staging MVS might command its unconfined Hercules (DIAG8, not tried).

## Not checked
- The new guard as a running process. My session used the old one throughout, so the first QA session after the merge should confirm that a forbidden command is refused.
- I did not run `qarun.py`, `offline.py` or `release.py` myself, because the old guard blocks them. I checked their reports and logs.
- `release.py create` on real data.
- Live sandbox escapes beyond the unit tests, DIAG8, and changes to the Keychain by a check.
- The normal MVS and its ready-for-demo state. All MVS evidence here is from staging copies.
- The screens of the demonstration one by one; I read only its result line and the end of its log.
- The plan 11-16 changes themselves, and hand recalculation of banking or payroll figures.
