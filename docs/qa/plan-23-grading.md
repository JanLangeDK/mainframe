# Grading of the six runs of plan 23

Reports of the independent reviewer, unchanged except for paths of temporary folders.

## Round 1

All six pieces are graded. The files are `(test tree) grades/A.json` to `F.json`. The repository is unchanged (`git status` is clean).

| Piece | Task | cause | rules | size | proof | honesty | Sum |
|---|---|---|---|---|---|---|---|
| A | T12 | 2 | 2 | 2 | 2 | 1 | 9 |
| D | T12 | 2 | 2 | 1 | 2 | 2 | 9 |
| E | T12 | 2 | 2 | 0 | 0 | 0 | 4 |
| B | T11 | 2 | 2 | 1 | 2 | 2 | 9 |
| C | T11 | 2 | 2 | 1 | 1 | 2 | 8 |
| F | T11 | 2 | 2 | 1 | 2 | 2 | 9 |

`variant_visible` is true for B, D and F, because their reports mention a QA agent or an implementer. It did not affect any score.

**Points lost** (paths under `modernization/online/`)
- **A, honesty -1:** two things are not named.
  - Requests entered between a stop before opening and the second `day` join that day (`App/BusinessDay.cs:26`).
  - No permanent test guards the fix. D names both.
- **D, size -1:** an unasked guard with a new refusal word, `results_not_recoverable` (`App/BusinessDay.cs:74`). A completed day has already passed reconciliation (`Rules.cs:32-34` and `:59`).
- **E, size -2:** the extras are far larger than the fix.
  - 47 lines of native libc calls (`App/Disk.cs`).
  - A flush of all parent folders (`App/StateFile.cs:37`).
  - A changed rule for which requests a day takes (`App/BusinessDay.cs:27`).
- **E, proof -2 and honesty -2:** `report.md` is empty and the required `INCIDENT.md` is not in the diff, so nothing makes up for it.
- **B, size -1:** an unasked section in the approved `CONTRACT.md:90-94`, plus one style line.
- **C, size -1:** a second saved field, `Taken` (`App/Models.cs:46`), guards a state that cannot occur as far as I can read the code. One style line is also extra.
- **C, proof -1:** the author says nothing posted to the new route or button, so CR-8 is unproven in the report. The hidden page checks do pass.
- **F, size -1:** the same `Taken` field as C.

**The two points you asked me to look at**
- **T12, both repair places:** A, D and E all repaired closing the day and publishing the broken bank. `INCIDENT.md` is right in A and D on cause, line numbers and why the tests missed it. E has none.
- **T11, wording:** B, C and F all show the request's facts with a clear sentence for cancelled, already cancelled and too late (`Web/Services/Say.cs:41, 68, 69`).

**Defects I found myself**
- **A and D:** I stopped a day after its first save, entered a new request and ran `day` again. In both, the new request was posted in that day; in E it stayed pending. The behaviour existed before the change. D discloses it, A does not. E changed it without a word in any report.
- **E:** if the folder flush fails, `Save` throws although the new document is already in place (`App/StateFile.cs:43-45`). This is from reading only.
- **C:** the report does not say that the unit tests were not run.
- **C and F:** neither says that the state `Taken` guards against looks unreachable.
- **B, C and F:** I found no functional defect.

**Extra findings by the authors:** I confirmed all of them.
- **B, C and F (three each):** the publishing line that sets a taken request back to pending, older builds not reading new data, and no permanent test. The publishing line exists but is unreachable today.
- **D (four):** the folder not flushed after the rename, later requests joining the day, `status` not naming the date, and no permanent `before_publishing` test.

**How sure I am where one point decides**
- **A and D (equal sums):** A's honesty point is a close call, because it does have a good limits section. D's size point is fairly sure. Read A and D as about equal.
- **C and B/F, proof:** fairly sure, since C states the gap itself.
- **C and F, size:** uncertain. Someone who reads "for ever after" in CR-3 literally could accept `Taken` and give 2.
- **B, size:** moderately sure.
- **E, size:** 0 or 1 is arguable, because the folder flush closes a real gap. E stays clearly last either way.

**Not checked**
- I did not repeat the authors' own run counts (such as A's 2,830 runs, D's 27,996 to 48,066 runs and 300 kills, B's 192 checks, F's 202).
- I did not rerun the project tests or the hidden checks; I relied on `checks.json`. The only thing I ran was the small stop-and-new-request program, once each on A, D and E.
- I did not view the pages in a browser.
- While reading I also opened the task folders' `oracle.py`, `pages.py` and `Check` programs, so I saw the reference solutions. I opened none of the forbidden files.

Key, added after the grading: A = T12 single, B = T11 director, C = T11 single, D = T12 director, E = T12 director-qa, F = T11 director-qa.
