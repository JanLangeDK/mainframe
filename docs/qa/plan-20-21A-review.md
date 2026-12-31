# Independent review of plans 20, 21 and 21A, and of the corrections to 19A

Reports of the independent reviewer, unchanged except for paths of temporary folders.

## Round 1

# QA of plans 20, 21, 21A and the 19A fixes

Commit under review: `51aa9fd` (HEAD of local main), range `1c3f105..51aa9fd`. The working tree equals HEAD for modernization, scripts, tests and docs.

## Verdicts
| Plan | Verdict | Reason |
|---|---|---|
| 20 | **FAIL** | The solution does not build from a clean checkout without internet (H1). `pages`, `web` and `dotnet` all FAIL, so no page has been verified independently. |
| 21 | **FAIL** | Same blocker. The source is largely sound, with the findings below. |
| 21A | **FAIL** | Same blocker, plus one field of the MVS account screen is missing (M5). |
| 19A fixes | **PASS WITH FINDINGS** | The fixes are real, and pass confined at `56d558f`. F7 is only partly closed (M1). |

The FAILs come from one cause that should be a one-line fix. By reading I found no wrong amount and no way for a teller to see another user's request or account. That is source review, not a test result. After the fix, `dotnet`, `pages` and `web` must be run again before 20, 21 and 21A can pass.

## Runs (all through qarun.py)
Reports are in `results/qa/<folder>/report.json`.

| Commit | Check | Verdict | Folder |
|---|---|---|---|
| 51aa9fd | offline | PASS | 51aa9fd-20261231-003542-offline |
| 51aa9fd | dotnet | **FAIL** (build) | 51aa9fd-20261231-003542-dotnet |
| 51aa9fd | pages | **FAIL** (build) | 51aa9fd-20261231-003542-pages |
| 51aa9fd | web | **FAIL** (build) | 51aa9fd-20261231-003542-web |
| 51aa9fd | modern csharp-semantic | PASS, 19/19 | 51aa9fd-20261231-003841-modern-csharp-semantic |
| 663f48d (plan 20 commit) | pages 01-roles-and-search | **FAIL** | 663f48d-20261231-003900-pages-01-roles-and-search |
| 56d558f (19A fixes, no Razor yet) | dotnet | PASS, 194/194 | 56d558f-20261231-003625-dotnet |
| 56d558f | web | PASS, 10/10 (host part only) | 56d558f-20261231-003625-web |

I read the full log of the `dotnet` failure. `pages` and `web` end with the same .NET first-run output; I did not open their full logs, nor that of 663f48d.

`results/qa` has no earlier run of 663f48d or 51aa9fd, so the confined checks were apparently not tried before handing over. The implementer's own files `results/equivalence/20261231-003342-web.json` and `...-003239-dotnet.json` show 194 ok steps each. Both are marked `663f48d...-dirty`, on a machine with the package cached. That is not independent evidence for this commit.

## Findings

### HIGH
**H1. The .NET bank needs a NuGet package from the internet; a clean checkout does not build offline.**
- **Evidence:** `51aa9fd-20261231-003542-dotnet/output/check.log`: `Web.csproj : error NU1301: Unable to load the service index for source https://api.nuget.org/v3/index.json`. The generated `obj/Web/project.assets.json:9` names `Microsoft.AspNetCore.App.Internal.Assets >= 10.0.2`.
- **Cause:** the SDK sets `RequiresAspNetWebAssets` to true when a web project has `.razor` files (`Microsoft.NET.Sdk.Web.ProjectSystem.targets:103`). It works on the developer's Mac because version 10.0.2 is in `~/.nuget/packages`.
- **Consequences:**
  - Independent QA cannot run any check of these plans.
  - Even the application-only `dotnet` check broke, because it builds the whole solution.
  - "No packages" in README, and "without ... packages" in D-041 and D-042, are not true.
  - `test_no_packages` (`tests/unit/test_dotnet_boundaries.py`) passes anyway, because it only searches for the word `PackageReference`.
- **Suggested fix (not tried):** `<RequiresAspNetWebAssets>false</RequiresAspNetWebAssets>` in `Web/Web.csproj`; the pages use no Blazor script. Also let a test check the restored `project.assets.json`, or build with an empty package folder and no source.

### MEDIUM
**M1. The type of a new request is not validated; an unknown number is stored and later posted as a withdrawal.** From source, not executed.
- **Where:** `Web/Services/RequestPages.cs`, `New([FromForm] RequestType type)`; `App/Requests.cs`, `NewRequest`.
- **Scenario:** a signed-in teller sends the normal form with `type=7`. Enum binding accepts numbers, and `NewRequest` does not check them. The document keeps type 7. `Models.cs` `TakesFrom` treats it as outgoing, and `Words.BatchType` maps everything unknown to `WDL`.
- **Effect:** the user sees type "7", and the money leaves the account as a withdrawal. It also breaks the rule "validate input at endpoint boundary".
- **Fix:** refuse with `Enum.IsDefined`, and set `allowIntegerValues: false` in the converter in `Words.cs` (the remaining part of F7).

**M2. The confirmation page shows "Status: Pending" before anything is recorded.**
- **Where:** `App/Requests.cs`, `Judge` returns the draft with `Status = Pending`; `Web/Pages/RequestPage.razor:5-7` prints it through `RequestFacts`.
- **Scenario:** the teller presses Check, reads "Pending", closes the browser and believes the request is recorded. In the contract (C05) pending means recorded.
- **Fix:** do not show a status, or show "Not recorded", for outcome `checked`.

**M3. Wrong programs that every test would let pass.**
- **Request list:** remove `rights.MaySee(r)` from `ListRequests`, and a teller sees everybody's requests. No test looks at the content: the driver does not call it, `webbank.py` uses `/requests` only with `number=`, and `page_checks` asks only for status 200. The one count in `request_checks` runs when only the teller has requests. The status filter and the paging of this list are untested too.
- **Confirmation page:** `webbank.checked/confirmed` read only the outcome and the hidden inputs. Swapped accounts or a wrong amount in the shown facts would pass.
- **Visible words:** status, movement type, reason and stage are read from `data-code` or `data-reason`, not from the text. A page that says "Deposit" for a withdrawal, or "Posted" for a rejected request, passes (only the latest-requests table is read as text). So the sentence in D-042, "A page that shows the wrong field fails a case", claims too much.
- **Fix:** a teller/supervisor content test of `/requests`, a comparison of the confirmation facts, and visible text beside each code.

**M4. "Show" with an empty date very probably gives a bare 400 page.** From framework knowledge, not executed.
- **Where:** `AccountPages.History(DateOnly? from)` and `ReportPages(DateOnly? day)`; forms in `HistoryPage.razor` and `DayChoice.razor`.
- **Scenario:** open a history, leave the date empty (its first state) and press Show. The browser sends `?from=`, and Minimal API does not turn an empty query value into null for `DateOnly?`.
- **Fix:** accept the text, treat empty as none, and show a message on the page for wrong input. Add `?from=` and `?day=` to `webtest.py`.

**M5. The account page omits "last active", which the MVS screen shows, and the web adapter does not report the gap.**
- **Where:** `banking/online/bms/OBSINQ.bms` has the field `LAST ACTIVE`. `AccountView.LastActive` exists and the driver reports it. `AccountPage.razor` does not show it, and `webbank.inquiry` leaves it out silently.
- **Why it matters:** 21A says no omitted function may be silently marked complete.
- **Fix:** show it and add it to a case, or record it as an accepted difference.

### LOW
- **L1. Last shown day reaches people without the right.** `ReportPages.Day` calls `bank.Progress()` without a user, and the page puts the day into the date field beside the refusal. A user taken off the access list still learns it (case 10: "not even look"), and `webbank.py` does not report the field. It also contradicts README: "Every use case takes the user". Choose the default day inside the authorised use case.
- **L2. The operator command creates data before it understands the command.** `Operator/Program.cs` calls `Create` first. `status --data /typo` makes a new bank there and reports "last completed none"; a wrong command creates one too. Parse first, and create only in the web program.
- **L3. A damaged access file crashes the operator command.** Broken JSON, `null` or a missing `Accounts` is an unhandled exception instead of `refused wrong_list`. The old list stays, so nothing is lost.
- **L4. RUNBOOK misses one stop.** After a kill between taking the requests and the backup, requests show "In batch" but no day is in progress. The answer is `day` again; only DEMO.md says so.
- **L5. `/sign-out` has no forged-form protection,** because the endpoint binds no form. The SameSite cookie stops other sites; another program on localhost could sign the user out.
- **L6. "The number stays yours"** (`RequestPage.razor:13`) is wrong for a supervisor finishing a teller's number, and for a number that expires.
- **L7. Repeated spaces in a request text** are collapsed by the browser, and `webclient.field()` collapses them too, so no test notices. The contract says the text is shown as kept.
- **L8. Wrong month input** (`?month=x`) shows the newest statement instead of an error.
- **L9. D-042 says whoever opens the page could also read the data file.** Another account on the same Mac can reach the port, but not necessarily the file.
- **L10. DEMO.md opens the browser right after starting the program in the background;** it may not be listening yet.
- **L11. HANDOFF and the status lines of the plans are not updated.** Expected before acceptance, but part of "Completion".

## 19A fixes
| Fix | Result |
|---|---|
| F1 archive before the first day | Real. `BusinessDay.cs` returns completed without touching numbers; the new steps with N0 in case 09 pass at 56d558f. |
| F2 hidden fields | Real in the driver. The web adapter still drops some (M5, L1; also the statement's customer). |
| F4 options | Real. Only the command line is read; the host test with hostile environment values passes. |
| F5 text limit | Real, 24 characters, `text_invalid`. Tested in `webtest requests`, which I could not run. |
| F6 damaged data | Real. `damaged`, `null` and `{}` stop the start and are not replaced; health answers 503. |
| F7 enums | Written as words now; numbers are still accepted (M1). |
| F8 async | Real for file reading and access lists. |
| F10/F11 README | Rewritten; "No packages" became untrue with the pages (H1). |
| F12 qarun | Real: folder names include the check; a port is open only for `pages` and `web`, with a unit test that passed in `offline`. |
| F13 flush after rename | Present in `StateFile.Save`. Not testable without a power failure. |

## Criteria
| Criterion | Result |
|---|---|
| 20: same inquiry results, unauthorised access refused | **Not verified at this commit** (H1). By source: rights are asked in every user use case, and "not yours" equals "does not exist". |
| 20: starts and works without a mainframe | **Not met** for a clean checkout offline. The unit test for no mainframe connection passes. |
| 21: workflows match, including negative, duplicate and restart | **Not verified at this commit** through pages. The use cases passed 194/194 at 56d558f. |
| 21: batch contracts intact | C# version 19/19 at 51aa9fd; the range changes nothing in `modernization/banking`. The other five versions were not run. |
| 21A: every report and operator control present | By source, all 17 capabilities have a page or a command; one screen field is missing (M5). |
| 21A: values, rights and recovery match | **Not verified at this commit.** |

## Checked by reading
- **Recalculated by hand:** 1001: 1500.00 + 100.00 - 25.00 - 100.50 = 1474.50. 1002: 25100.50 x 0.025 / 365 = 1.7192, paid 1.72, so 25102.22. Case 03: 27550.00 + 300.50 - 1275.00 = 26575.50. DEMO.md and `demo.json` agree.
- **Pages:** no financial calculation, and all output goes through Razor's escaping. Sign-in always returns to `/`, so there is no open redirect.
- **Forms:** those that bind form fields carry forged-form protection. A repeated confirm is recognised by its number.
- **Stops:** every stage I followed can be continued with `day`, `restart` or `publish`.
- **`scripts/kicksbank.py`:** the new account and to fields match `OBXFR.cbl` SEND-RESULT (CASH is the other side) and the labels in `OBSRES.bms`. The text columns match those already used for the rejection reason. Only MVS can prove it.

## Not checked
- Any running page, form, stop or demo at 51aa9fd; the rendered look in a browser.
- Everything on MVS, including the changed kicksbank fields and case 09 before the first day.
- DEMO's "under a second", and the c3270 side of the demonstrations.
- M1 and M4 are not executed; each needs one short test.

## Round 2

# Second QA review of plans 20, 21, 21A and the 19A fixes, commit `639a81c`

## Verdicts
| Plan | Verdict |
|---|---|
| 20 | **PASS WITH FINDINGS** |
| 21 | **PASS WITH FINDINGS** |
| 21A | **PASS WITH FINDINGS** |
| 19A fixes | **PASS WITH FINDINGS** |

- H1, M1, M2, M4 and M5 are closed. M3 is closed except for one gap (N2).
- All four checks have passed confined at this commit.
- One new MEDIUM finding (N1): the web program sometimes fails to start during the checks. It happened in 2 of my 5 runs that start it. I could not determine the cause.
- These verdicts cover the Mac side only. The MVS side is open until the full acceptance.

## My runs at 639a81c
Reports are in `results/qa/639a81c-20261231-<time>-<check>/report.json`.

| Time | dotnet | pages | web | offline |
|---|---|---|---|---|
| 004704, all four in parallel | PASS 194/194 | **FAIL 175/176** | PASS 53/53 | PASS |
| 004751, alone | - | PASS 194/194 | - | - |
| 004826 (offline 004825), all four in parallel | PASS 194/194 | PASS 194/194 | **FAIL** at the first start | PASS |

- I repeated checks that had already passed only to recreate the parallel load, after the first `pages` failure.
- Another set at 004616 is not mine. Its `pages` and `web` logs show every step passing; I use it only as background.
- `modern csharp-semantic` (19/19 at 51aa9fd) was not repeated, because `modernization/banking` did not change.

## New findings

### N1, MEDIUM: the web program sometimes cannot open its port in the confined checks
- **Evidence:** `004704-pages/output/check.log` (case 01 never ran, the other ten cases passed) and `004826-web/output/check.log` (nothing ran). Both say `the application did not start`, with a stack ending in `LocalhostListenOptions.BindAsync`.
- **Pattern:** both times it was the first start of the run, with the other three checks running beside it. The one run alone passed.
- **Cause: unknown.** `webclient.py` keeps only the last 1,500 characters of the log, which cuts off the line with the actual error. No other run using these ports overlapped, as far as `results` shows. The macOS sandbox is one possibility: `qarun.py` itself notes that port rules were unreliable in some runs. A fault of the program is not excluded.
- **Effect:** a good commit can get FAIL, and a real start problem could be dismissed as chance.
- **Fix:** first keep the whole log, or its beginning, so the next failure names the error. Then fix the cause. Do not add a blind retry.

### N2, LOW: the outcome of a page is still read from a hidden attribute (rest of M3)
- **Where:** `webclient.py` takes `data-outcome`. The visible sentences from `Say.Good` and `Say.Outcome` are compared by no test.
- **Scenario:** a page says "Recorded" while nothing was recorded, and every check passes. The sentences are correct today, by reading.
- **Also untrue:** "nothing hidden in the page is used" (`webbank.py`) and "Only what a person can read is compared" (D-042).
- **Fix:** map the visible sentence to the outcome, as is now done for reasons and stages.

### N3, LOW: some wrong input still gives a bare 400 page
`?status=lost`, `?page=x` and `type=abc` fail before the page code, so `WrongInputPage` is not shown. No normal button sends these.

### N4, LOW: one kind of wrong access list still crashes the operator command
`"Accounts": [null]` should pass `Strict`, because .NET does not check list elements, and then fail in the account pattern in `SetAccess`. The old list stays. From source, not executed. Fix: test for null there too.

### N5, LOW: the web adapter does not report the customer number of a statement
The page shows it and the driver reports it, but `webbank.statement` leaves it out, so a wrong number there would pass.

## Finding table
| Finding | State | Evidence |
|---|---|---|
| H1 package from the internet | **Closed** | `RequiresAspNetWebAssets=false`; the build works with an empty package folder and no network. New check "no package is needed" passes. |
| M1 unknown request type | **Closed** | `Enum.IsDefined`, and numbers are no longer accepted in the document. "a type that does not exist gets no number" passes, and the next number is still the first. |
| M2 "Pending" before recording | **Closed** | The confirmation shows "Not recorded"; checked. |
| M3 wrong programs that pass | **Closed except N2** | Request list per user, status filter and all confirmation facts are now compared. Movement, status, reason and stage are read as visible text. |
| M4 empty date | **Closed** | "an empty choice is none" passes for history, statement and requests; an empty report day opens the last one. |
| M5 last active | **Closed on the Mac** | Shown on the page and expected in case 03. MVS side open. |
| L1 last day shown without the right | **Closed** | `LastShown` uses the authorised use case; the teller's page no longer holds the day. |
| L2 operator command makes a bank | **Closed** | Exit 2, 2 and 5 with no file made. |
| L3 damaged access file | **Closed except N4** | Five wrong files are refused and the data is unchanged. |
| L4 RUNBOOK | **Closed** | The third kind of stop is described. |
| L5 forged sign-out | **Closed** | "a forged form signs nobody out" passes. |
| L6 "stays yours" | **Closed** | Sentence replaced. |
| L7 spaces in a text | **Closed** | `pre-wrap`; the check compares the raw text. |
| L8 wrong month | **Closed** | 400 with an explanation. |
| L9 D-042 wording | **Closed** | Names other accounts on the same Mac. |
| L10 DEMO start | **Closed** | Waits 3 seconds. |
| L11 documents and status lines | **Open** | Planned for acceptance. |
| N1 to N5 | **New** | See above. N5 is the rest of an earlier remark. |

## New code
- **`Typed.cs`:** correct. It accepts exact formats only, treats empty as none and is independent of the language setting.
- **`WrongInputPage`:** answers 400 and reveals nothing.
- **`ReadAccess` and `Strict`:** correct except N4.
- **Operator command:** it parses first, then requires a readable bank.
- **`Host.listening`:** a sound idea. It makes sure the answer comes from the program just started and not from another one on the port.

## Criteria
| Criterion | Result |
|---|---|
| 20: same inquiry results, unauthorised access refused | **Met on the Mac:** 194/194 through the pages, plus the page checks for foreign accounts and numbers. |
| 20: both start and can be shown; .NET works without MVS | **.NET met**, confined and without network, apart from N1. The MVS demonstration was not run by me. |
| 21: workflows match, including negative, duplicate and restart | **Met on the Mac:** cases 02 to 07 and 11, eight clicks at once, and `kill -9` while recording and during a day. |
| 21: independent start, batch contracts intact | **Met for the C# version.** The other five are unchanged and were not run. |
| 21A: every report and operator control present | **Met:** all 17 capabilities have a page or a command, and the missing field is there now. |
| 21A: values, rights and recovery match | **Met on the Mac.** The demonstration figures equal the hand-derived `demo.json`. |

## Open until the full acceptance on MVS
- The changed fields in `scripts/kicksbank.py`: account, to, texts and last active.
- `last_active` in case 03, and archiving before the first day in case 09.
- The c3270 side of the demonstrations.

## Not checked
- The look of the pages in a real browser.
- DEMO's "under a second".
- N3 and N4 by execution.
