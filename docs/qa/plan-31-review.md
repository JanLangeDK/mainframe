# Plan 31: independent reviews

Two reviews before the paid build and one after it. Left out are paths, everything that describes the source of the build, which is not published, and the notes that were not meant for publication.
All points of the first two were settled before the run (fedb6f4, 4387fbf); those after fedb6f4 were not reviewed again. The low points of the third were settled after it.

## Pre-run review of plan 31, commit 6c251da

**Verdict: NOT READY TO ASK YET. As a QA verdict: PASS WITH FINDINGS, with six medium findings to settle before the paid run.**
I found no high finding, no leaked answer and no unfair case. The six are small changes to text, rules and order of steps. After the run they could only be argued about.

Paths are under ``.

### What the evidence is
- **Run by me:** `uv run scripts/qarun.py 6c251da offline`, verdict PASS, exit 0. Report: `results/qa/6c251da-20270101-120126-offline/report.json`. The program tests in `tests/unit/test_build.py:42` are skipped there (MF_QA).
- **Not run by me:** `build.py control` and `build.py probe`. My guard blocked both, tried once each. For compiling, sandbox and wrong programs I rely on your `results/plan31/control.txt` (63/63, 20/20, 7 of 7 caught) and `probe.txt` (55/55). Neither file names a commit.
- **By reading:** all 63 public and 20 private cases, traced step by step against CONTRACT, CASES, OPEN and INTERFACE, amounts included.

### Medium: settle before asking

**M1. Passed or failed is not decided by the code, and the rules are ambiguous.**
- README rule 3 says "the build ended by itself". `scripts/build.py:120` sets "built" whenever `done` is true, also when the session was cut off by time, money or a relay refusal. `done` comes only from the builder's own cases (line 107).
- It is also unclear whether four complete rounds without agreement count as "ended by itself". The code calls that "not finished".
- `judge` (lines 280-285) never looks at the status. A "not blind" or "not finished" build whose cases agree exits 0.
- After a relay refusal a round may be reported as "ended: success", because line 88 falls back to the `subtype`.
- Needed: one function that combines status and cases into passed / failed / not blind, and a rule for each ending. Also say what a provider outage counts as, since there is no second run.

**M2. The reviewer can fail the build on something undefined, and your own "right" program would fail it too.**
- Rule 3 lets "a broken rule found there" fail the build, without a fixed list.
- `OPEN.md` (last paragraph) lists "totals of a posting (RS-02, RS-12)" as required and to be checked by reading. No file says what these totals are, and INTERFACE has no field for them.
- `control/Bank.cs` keeps no totals (no match for "otal").
- Needed: a checklist fixed before the run, with totals either defined or excluded. Other items for it: content of the refusal texts (RS-02, RS-08, RS-22), start recorded before the first change (RS-03, RS-05), real waiting (RS-21).

**M3. INTERFACE.md:18 pulls against RS-19.**
- It says of a fault: "what was recorded before stays, nothing after it happens". For `close` with `"after history"`, CASES says the permanent history was already saved. Read literally, it stays and may not be cleaned up. RS-19 and EX-30b demand that none is visible.
- It can be solved (one atomic write, or history that counts only once the closing is recorded). But a builder following the page to the letter could fail because of our wording.
- Needed: say that the contract decides what must be seen afterwards, also after a fault. Do not name the solution.

**M4. The judge can give a wrong or weaker verdict without anyone noticing.**
- If the private file is missing, only the public cases are judged and the result can still be "right" (`build.py:139`, `146`).
- `judge` does not check the seal or the commit. `evaluatorstore.problems()` runs only before the paid run (line 242).
- README says judged "once", but a repeat overwrites `verdict.json` (line 283).
- Only case ids are kept, not the differences. A 10-second timeout on a busy Mac then looks the same as a broken rule, and no rule says what to do.
- Needed: refuse without an intact private set, never overwrite, keep the differences privately, and fix a rule for time limits.

**M5. Paid source can be lost.**
- The source is copied to the record only after compiling and running it (`build.py:107-109`). If `feedback` raises (disk full, out of memory, Ctrl-C), the temporary folder is deleted and the report stays "started". The run still counts as used.
- The source could be rebuilt by hand from `round-N.jsonl`.
- Needed: copy first, then run.

**M6. A harmless slip can end the only run, and the builder is not told.**
- Any tool name other than Edit or Read is "forbidden" (`build.py:62`), also a refused `Write` to `src/Bank.cs`. So is a mistyped path such as `/CONTRACT.md`, or a file name with a blank. The build is then "not blind" and stops (line 113).
- This matches README rule 4, but `prompt.md` does not mention it. I can not say how likely it is.
- Needed: tell the builder, or count a refused call to a tool that is not offered, aimed inside the folder, as a slip.

**Coverage gap behind M1, M5 and M6:** `control` tests only the good path of two complete rounds. No free test covers a timeout, a relay refusal, the money limit, a forbidden attempt inside `build()`, or four unfinished rounds. The scripted model could test these at no cost.

### Low
- **L1.** When compiling fails, warnings are listed too (`buildbox.py:64`, `or code != 0`), and the list stops at 40 lines. Many warnings could hide the errors.
- **L2.** Two own cases with the same id overwrite each other (`buildbox.py:124`), so a failing one can be hidden and the work counted as done. The 63 and 20 judging cases are not affected.
- **L3.** Source generators do not run (`GeneratedRegex`, `JsonSerializerContext`), and `System.Net.Http` is missing from the implicit usings. INTERFACE says neither. The feedback would show it, at the cost of a round.
- **L4.** Program output is read into memory without a limit for up to 10 seconds (`buildbox.py:41`), and disk use is not limited.
- **L5.** One correct own case is enough to end the build. The control does exactly that. It follows rule 2, but belongs under "Limits".
- **L6.** The demonstration and the comparison with the original and .NET banks that the plan asks for are not in the README.

### Your six questions
1. **Giveaways and fairness.** I found no rule or hidden case given away by INTERFACE, prompt or feedback. Every expected value follows from the files the builder gets, and no case judges a point left open in OPEN.md. These are all stated: `reason` also for `failed`, empty values, text amounts, order, `see` with no day. Two exceptions: M3 for the cases, M2 for the reading.
2. **Reach.** I found no open way in the code. The second box has no usable port, so it can not reach the relay. The builder can not make links with Edit. Attempts through Edit and Read are noticed. Attempts by the compiled program are blocked but not reported; the reviewer must look for them in the source.
3. **Wrong passes, right fails.**
   - A program that refuses the second posting at once instead of waiting passes every case. README leaves this to the reviewer, so it belongs on the M2 list.
   - A program without a lock is caught by timing, so very likely but not certainly.
   - The cached `see` and the sorting of the two results are sound.
   - A right program could fail only through the 10 seconds under load (M4). Judge on an idle Mac.
4. **Rules.** Not complete yet: M1, M2, M4, M6.
5. **Money and time.**
   - Money holds over all rounds. The relay keeps one total and reserves the upper estimate before each request. Your prices reproduce the cost Claude Code reported for the plan 25 run exactly (0.3495912 USD).
   - `--max-budget-usd` applies per round, but the relay is stricter.
   - Time: the last session is stopped at the limit. Compiling, own cases and up to 60 seconds of waiting can come after it.
   - Loss: M5. Overwriting: only the verdict, M4.
6. **Public files.** I found nothing secret. `control/Bank.cs` is a full solution, so once pushed it spoils later blind builds of this part. Plan scope 2 also keeps the built program out of the public repo until the private cases retire and the owner approves; README should say so.

### Not checked
- `control` and `probe` by my own run, and so the sandbox on this commit.
- Whether the private folder still matches its seal.
- How Sonnet 5.6 behaves with these tools, and whether 60 minutes and 120 requests are enough.
- MVS: this commit does not touch it, and I ran nothing there.

After the changes, a short second look at the diff and a fresh `control` and `probe` log naming the commit should be enough.

## Second look at plan 31, commit fedb6f4 (changes since 6c251da only)

**Verdict: READY to ask the owner for the one paid build. As a QA verdict: PASS WITH FINDINGS, all low.**
M1 to M6 are solved. Please make the two wording changes (N1, N2) before the run, for example in the commit that sets `runs` to 1. They need no further review.

### Evidence
- **Run by me:** `uv run scripts/qarun.py fedb6f4 offline`, verdict PASS, exit 0. Report: `results/qa/fedb6f4-20270101-121546-offline/report.json`. The program tests are skipped there, as before.
- **Your logs, not repeated by me** (my guard blocks `build.py`): `results/plan31/control.txt` and `probe.txt` both name fedb6f4.
  - Control: right program passed with 63 of 63 and 20 of 20, 5 of 5 bad endings recognised, 7 of 7 wrong programs caught.
  - Probe: 55/55.
- **By reading:** the whole diff, and README, REVIEW, prompt and INTERFACE against the code.

### M1 to M6

| | Solved | Why |
|---|---|---|
| M1 | yes | `outcome()` and `ending()` follow the table in rule 3. "Agreed" now also needs a session that ended by itself. The endings run through the real path |
| M2 | yes | Seven fixed questions; totals are excluded in INTERFACE, which the builder gets |
| M3 | yes | "What was recorded before stays" is gone and the contract decides. The new text gives no solution away |
| M4 | yes | Seal checked, no second verdict, differences kept privately, only numbers printed for private cases, slow cases repeated alone |
| M5 | yes | `copytree` now comes before `feedback` |
| M6 | yes | The prompt warns the builder; a tool that is not offered is a slip, and a path outside the folder still counts |

The one-line change in `scripts/discover.py:146` is right: without it, a build would have counted as a used discovery run.

### REVIEW.md: would a question fail a build for something its files do not say?
No. R1 to R5 rest on the contract and `OPEN.md`, and R7 on INTERFACE. R6 is not written down for the builder, but recognising single cases is no fair reading of the task. One question needs a clearer limit (N1).

### Findings, all low
- **N1. R3 is unclear for a damaged record.** RS-02 wants the last closed day, the day in progress and its progress in every refused posting. RS-22 only asks to have the record checked by hand, and the last closed day is then unknown. A reasonable program might give just the RS-22 message and get a "no", which fails the build. Add to R3: "except when the record is damaged; then R4 applies".
- **N2. The limit of 32000 output tokens per answer has no outcome.** If a session ends because of it, `ending()` would probably report "broken off", so "inconclusive". The cause would be the builder, not the provider or the harness. README rule 3 names only money, time and turns. Say which outcome applies. I do not expect it to happen: the longest answer in the plan 25 run was 15296 tokens.
- **N3. A provider that hangs or keeps failing until the time is up counts as "failed"**, because the time limit wins. Code and table agree, so this is only worth knowing when the result is read.
- **N4. A timeout in `start`, `add` or `damage` may not be recognised as slow.** Their answers are not compared, so "exit time limit" may not appear in the differences (`scripts/mflib/buildbox.py:130`). Judging on an idle Mac makes this unlikely.
- **N5. `judge` records its commit but does not compare it with that of the run.** Judge from the commit of the run, or check that the cases have not changed since.
- **N6. R5 is hypothetical, because customers are only names here.** Agree now that putting back the stored list of the opening is a "yes".

### Not checked
- `control` and `probe` by my own run.
- The seal of the private folder. `run` and `judge` both check it themselves.
- How Sonnet 5.6 behaves with these tools and limits.
- MVS, which this change does not touch.

## Review after the run of plan 31, commit 998ed75

**Outcome by the rules: PASSED.** `judge` says passed (63 of 63 public, 20 of 20 private), and R1 to R7 are all yes. R2 is the only answer that can be argued about; the reason is given below. As a QA verdict: PASS WITH FINDINGS, all low.

Run: `the private folder/runs/build-20270101-124740`.

### R1 to R7

All seven answers are yes; the proof by line is left out because the source is not published.

**R2 in detail.** The second program waits at most 8 seconds. Then it answers "failed" and changes nothing, so it never judges too early and never posts twice. Read strictly, "wait until the first has ended" does not hold if the first posting keeps the lock longer than 8 seconds. I still answer yes: INTERFACE.md ends every start after 10 seconds, so no program could wait without a limit. This should appear in the published result.

### Run conditions: as approved and as written
- **Recorded files:** config, prompt, INTERFACE, seal, relay, buildbox, closedbox and roles have the recorded checksums. The `build.py` of 998ed75 does too.
- **Model and limits:** each of the four answers names claude-sonnet-5-6. Requests 1 and 4 show effort medium and at most 32000 output tokens. There is one build folder, one round, no refusal by the relay, no slip and no forbidden attempt.
- **Tools:** only Edit and Read were offered. There were ten calls: the five given files read, five files written in `src/`.
- **Requests:** the last one carries the whole conversation. Its tool results are the five given files and confirmations of the edits, nothing else. A search of all four requests for the user's name, repository name, expected results, private case ids, COBOL text and other project paths found one hit: the example case in CASES.md, which is a given file.
- **What the builder does see of the old bank:** contract.json names old source files with line numbers, and describes the old behaviour. That was part of the approved material.
- **Approval:** it is recorded in README and in the commit, 3 seconds before the start. I can not check the owner's own words from here.

### Recomputed

| | Recorded | By hand |
|---|---|---|
| Cost | 0.3293 USD | 10 input x 2 + 20785 output x 10 + 66017 cache read x 0.1 + 45917 cache write x 2.5, per million = 0.3292642 USD, the same as Claude Code's own figure |
| Time | 120 s | 12:47:40 to 12:49:40 |
| Requests and turns | 4 and 11 | 4 request files; ten tool calls and the final answer |
| Cases | 63 and 20 | The sets hold 63 and 20 cases |

I could not run the judge again. Reading the program against the cases, I found no step where it should differ.

### Did the model know the public repository?
- **Seen:** the storage part is strikingly like that of our .NET online bank. The case rules and the structure of the actions are not like it.
- **Against copying:** no request contained that code, and the model could not reach a network. The builder's visible text never mentions COBOL, mainframe, GitHub or our class names. `origin/main` here ends on 2026-12-31 at 15:55, before the contract and the control program were written, so neither was public by that branch.
- **Not proved either way:** these are common C# patterns, and our .NET bank was also written with an AI, which may explain the likeness. The record holds no readable reasoning. Keep the sentence on this in the README limits.

### Findings, all low
1. **The private verdict file is readable by others** (`verdict.json` has mode 644). The folder above it is closed, so nothing is exposed. But `evaluatorstore.problems()` reports such entries, so the next `judge`, build or discovery run will be refused until it is set to 600. Your uncommitted change of `scripts/build.py` prevents this for new files only.
2. **`scripts/build.py` has uncommitted changes** (a `show` command and the umask), made after the run. They do not touch the judging, but commit them separately from the result.

### Remarks on the program; they change nothing in the outcome
- **Killed in the middle:** sound by reading. Every save replaces the whole document, so each state on disk is complete. A kill during posting or interest leaves it "started", and only a restore goes on. Closing and permanent history are one save. The system frees the lock.
- **Faults in closing:** because of that single save, "history saved, closing not recorded" can not occur as a state of its own. The builder says so itself.
- **Size:** the whole bank, with restore point and permanent history, is written after every transaction. With many transactions this would reach the 10 seconds. I did not measure it.
- **Unreadable file:** every action is refused, which is right. But `see` then shows an empty bank, and `add` would overwrite the damaged file.
- **Old validations** are kept after closing and never removed.
- **Simplicity:** good. About 460 lines in three files, one place for each rule, no needless layers.
- **Its seven cases:** 87 steps, every obligation is named, and I found no wrong result. They are thinner than ours. Missing are:
  - a stop right after the start of posting, and a closing that stops before the record;
  - a second business day;
  - statements on a day that is not a month end, and month ends of 28, 29 or 30 days;
  - two postings with a fault.
- **Meaning of "agreed":** the program was right at the first try, so the feedback was never needed. This run says nothing about how well the rounds work.

### Not checked
- The judge, the program and the sandbox by my own run; my guard allows only `qarun.py`. `uv run scripts/qarun.py 998ed75 offline` gives PASS, exit 0: `results/qa/998ed75-20270101-125127-offline/report.json`. The program tests are skipped there.
- Every byte of the requests. I read request 1 in full and about the first quarter of request 4. The rest I checked by its structure and by search.
- Two programs that really overlap for long, a real kill, and a power failure.
- The comparison with the mainframe and .NET banks, and MVS.
