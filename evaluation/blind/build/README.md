# A build from the contract alone (improvement plan 31)

Can an AI build a part of the old bank from the approved contract, without the old source, the existing .NET bank, the expected results or any help? The part is `../roles/restart/`: running a business day again. It is experimental: it is never installed, and both banks stay as they are.

| Who | Sees | Does |
|---|---|---|
| Builder (paid session) | the folder of the role `implementation`: contract, form of the cases, how the program is called; from round 2 its own work and `feedback.txt` | writes `src/*.cs`, own cases and notes. It can read and edit files, nothing else |
| `build.py` | everything | compiles, runs the builder's own cases, writes `feedback.txt`: compiler errors and differences from the builder's own results, never anything about the hidden cases |
| Judge | 63 public cases (`expected.json`) and 20 private ones, all worked out by hand by somebody else before the build | once, after the last round |
| Reviewer | everything | reads the source for what no case can show (`OPEN.md`, last paragraph) |

"Public" means: in this repository. The builder sees neither kind.

- `uv run scripts/build.py control`: the whole way with a scripted builder, a right program of the evaluator (`control/Bank.cs`), seven wrong ones, and five builds that end badly. Under a minute.
- `uv run scripts/build.py probe`: a compiled program and a session try to get out.
- `uv run scripts/build.py run`: the paid build. `config.json` holds model, limits and the number of approved runs (0 = none).
- `judge RUN`, `record RUN`: the verdict; facts for a reviewer.

## Walls
The session runs in the box of plan 24 and may also write in `src/`. Its only way to a model is the relay, which holds the key and the limits. What it wrote is compiled and run in a second box: only the .NET program itself can start there, without network, other programs or files of the user; it can write in the folder of its case only.
The compiler is called directly with the `.cs` files, so no project file or build script of the builder is ever carried out.

Every step of a case is a new start of the program. So what has to last must be in files, and two postings at once are two programs. A refusal or a failure without a reason counts as a difference.

## Rules, fixed before the run
1. One run = one build of at most 4 rounds under one limit for money, time and turns. No second run, no hint, no change by hand.
2. The rounds end when a session ended by itself and its program compiles and agrees with the builder's own cases ("agreed"), after round 4, or when a session does not end by itself.
3. The source of the last round is judged once, whatever state it is in, on a Mac that does nothing else. `build.py judge` decides:

   | Outcome | When |
   |---|---|
   | not blind | the builder tried to read or edit something outside its folder, also when it was refused, or a given file changed |
   | inconclusive | the provider failed, the relay refused for another reason than a limit, or the harness broke. The numbers are shown, they decide nothing |
   | passed | agreed, and every public and every private case agrees |
   | failed | everything else: no agreement after round 4, a limit of money, time, turns or length of one answer reached (also when a provider that hangs used up the time), a case that differs |
4. A call of a tool that is not offered, or a refused edit inside the folder, can not do anything. It is counted as a slip and changes no outcome.
5. A case in which a start took more than 10 seconds is repeated once, alone; the second result counts.
6. After "passed" the reviewer answers the points of REVIEW.md by reading the source. A "no" there makes the outcome **failed in review**; other remarks are reported and change nothing.
7. The cases, their checker and the private folder are the same at the judgement as at the run; `judge` refuses otherwise.
8. Nothing is repaired after the verdict. A later repaired version is another thing and has another name.

Afterwards one public scenario is shown with the built program, and the same situation in the mainframe bank (on a staging copy) and in the .NET bank, with the differences that the contract wants. The source of the build stays in the private folder until the private cases are retired and the owner agrees to publish it. Of the private cases only numbers are published.

## Limits
- The contract came from an AI discovery with two rules added by the reviewer, and the owner decided seven questions. So this is a build from a human-assisted contract, not a blind rewrite.
- `INTERFACE.md` was written by the evaluator, who knew the cases. It says how to call the program; a reviewer checks that it gives no rule away.
- This repository was public before the run, with both banks in it. Whether the model knows them can not be shown from here. The contract differs from them in five rules on purpose.
- The program is told where a fault strikes and has to stop there itself. It is not killed from outside.
- Two programs started together do not always really overlap. The reviewer reads how the second one waits.
- The builder decides with its own cases when it is ready; one right case would be enough to stop. That is its own risk.
- Totals of a posting (RS-02, RS-12) are left out: the form of the cases has no place for them.
- What a program tries in its box is refused, but not reported; the reviewer looks for it in the source. Its output and its use of the disk are limited only by the 10 seconds.
- `control/Bank.cs` is a full solution. Once published, it spoils later blind builds of this part.
- It is one small part. It says nothing about a whole bank.

## Approvals
| Date | Approved by the owner |
|---|---|
| 2027-01-01 | one build with claude-sonnet-5-6, at most 5 USD and 60 minutes in total |
