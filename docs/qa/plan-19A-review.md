# Independent review of plan 19A

Reports of the independent reviewer, unchanged except for paths of temporary folders.

## Round 1

# QA of plan 19A, commit 1c3f105 (range f8f7042..1c3f105)

**Verdict: PASS WITH FINDINGS.** 0 HIGH, 1 MEDIUM, 12 LOW.
- F1 is a real divergence from MVS that no case catches. Fix it, with a case, before you accept the plan.
- The verdict covers the Mac part only. The other five modern suites, the KICKS side and the c3270 demo depend on your acceptance evidence.

## Runs (qarun.py, clean snapshot)
All four reports name the full commit, have the same `source_sha256` (a5f4a32e...) and end with verdict PASS.

| Check | Result | Report |
|---|---|---|
| dotnet | 191/191 steps, 11 cases | results/qa/1c3f105-20261231-002316/report.json |
| modern csharp-semantic | 19/19 cases, golden match | results/qa/1c3f105-20261231-002317/report.json |
| web | 7/7 host checks | results/qa/1c3f105-20261231-002327/report.json |
| offline | 6/6 | results/qa/1c3f105-20261231-002331/report.json |

My first `web` and `offline` starts exited 4 before any check ran. That was a folder-name collision in the runner (F12), not a product failure. I restarted both.

## Plan criteria

**1. CLI and batch pass, no duplicated financial logic: met for csharp-semantic. The other five suites are not checked by me.**
- **CLI unchanged:** I compared the diffs of `EndOfDay.cs`, `Statements.cs` and `Store.cs`. Report line order, return codes, skipped steps, the BR-S02 failure path and the "customer not found" path are the same as before. The suite confirms the paths it covers.
- **No second set of rules:** posting, fee, interest, reconciliation, statements and day refusals all call the batch library. `App/Requests.cs` has its own submission checks. The contract allows that (C04 is "new"), and it takes `Rules.MaxAmount` from the library.
- **Figures recomputed by hand, all agree with the cases:**
  - Case 03: 50 - 1050 - 25 = -1025.00.
  - Case 05: total 12.12.
  - Case 06: 25000 x 0.025 / 365 = 1.712329; 1025 x 0.18 / 365 = 0.505479; 26003.49 x 0.025 / 365 = 1.781061.
  - Case 11: -979.00.

**2. Host starts, answers and stops without MVS: met. The c3270 demo is not checked.**
- The web log shows: health answers; the only sockets are `127.0.0.1:15080` and `[::1]:15080`, even with hostile `ASPNETCORE_URLS` and `Kestrel__Endpoints`; a foreign Host header gets 400; exit code 0; data kept over a restart; damaged data not replaced.
- The sandbox gave this run no route to MVS. No packages or infrastructure were added.

## Scope items
1. **Structure:** met. .NET 10, simple modular monolith.
2. **Reuse of the batch library:** met.
3. **Typed models, decimal, storage behind an interface:** met.
4. **Loopback host and tests:** met.

## What I looked for and did not find
- **Mixed or stuck states.** By reading: every control-record write is a complete version of the document, saved by an atomic rename.
  - A stop after requests are taken but before the day opens is continued by running the day again; they are taken again.
  - A stop in RESTORE, POSTING or INTEREST is continued by a restart.
  - A stop after BKCOMIT is continued by publishing.
- **Lost or doubled requests.** Read, check and save happen under one lock that also works between processes. Two operators running a day at once are stopped by the stage guards.
- **Leaks to a teller.** Rights are read again on every call, and refusals carry no data.
- **Host reachable from elsewhere.** No.
- **Sandbox wider than needed.** No. `web` adds only bind, inbound and outbound on localhost:15080, and `dotnet` gets no network.
- **.NET rules.** Minimal API, `Program.cs` has only start-up and the endpoint, `IStateStore` is justified by the test stops. One small exception is F8.

## Findings

### MEDIUM

**F1. Archiving before the first business day expires every unused number.**
- **Where:** `modernization/online/App/BusinessDay.cs`, `ArchiveRequests`, the `Old` function.
- **Cause:** with no completed day, `ctl.Last` is `"00000000"` and an unused number has `ShownDay` null, which becomes `""`. `CompareOrdinal("", "00000000") < 0` is true. The `not_published` guard passes too, because null equals null.
- **MVS excludes this case explicitly:** `banking/online/cobol/OBARCH.cbl:70`, `AND SC-LAST-DATE NOT = '00000000'`.
- **Scenario:** fresh bank, teller issues N1, operator archives, teller finishes N1. .NET answers `expired`; MVS records it. This breaks D-034 (only numbers of earlier days expire). I found it by reading both sources and did not run it, because no case has this sequence. Case 09 archives only after two days.
- **Fix:** archive nothing when `LastDay(ctl)` is null. Add steps for it to the cases, so that MVS confirms the answer.

### LOW

**F2. The driver drops fields the application returns.** `modernization/online/Driver/Player.cs`, `One`, `Line`, `Inquiry`, `Search`, `Statement`.
- Contract line 72 says adapters report everything they receive. Missing are a request's account and to-account, the text of a movement, last activity, and the statement's customer.
- Scenario: a program that shows the wrong to-account or the wrong text in the history passes all 191 steps.
- Fix: report them, and expect account, to-account and history text in at least one case.

**F3. The driver supplies an answer itself.** `Player.cs`, `Status`: `("open", true)` is a constant.
- Cases 01, 03, 07 and 08 expect `open: true`, so that field proves nothing about the application. It is defensible, since .NET has no closed state, but it should be visible.
- Fix: put it in `BatchStatus`, or document it in the driver and the contract.

**F4. General environment variables change the port and data folder.** `modernization/online/Web/Hosting.cs`, `GetValue("port")` and `GetValue("data")`.
- The default configuration also reads unprefixed variables and an `appsettings.json` in the current folder.
- Scenario: a shell with `PORT=3000` or `DATA=/x` starts the bank on another port, or with a new, empty-looking bank. It stays on loopback. `webtest.py` always passes both options, so it cannot notice.
- Fix: read both from the command line only, or use specific names. Add a test.

**F5. Request text is not limited or checked.** `App/Requests.cs`, `Send`.
- The batch card keeps 24 characters; the application stores any length and any characters, and rewrites the whole document on each change.
- Scenario: a very long text slows every later call. A text whose 24th character is half of an emoji is cut in the middle in `Card`; I did not test what the JSON writer does with it.
- Fix: decide a limit and refuse beyond it, before plan 20 adds a form.

**F6. Damaged or odd data is handled unevenly.** `App/StateFile.cs` `Load`, `App/OnlineBank.cs` `Create` and `Ready`, `Web/Program.cs`.
- A file containing `null` counts as "no data" and is overwritten at start, although `Create` says existing data is never touched.
- A file containing `{}` is accepted as a healthy empty bank.
- Damage after the start makes `/health` answer 500 instead of 503.
- Fix: treat only a missing file as new, and check a format version.

**F7. Enums are saved as numbers.** `App/StateFile.cs` `Save` uses default options, not `Words.Json`.
- Scenario: a later plan inserts a value in `RequestStatus`, `RequestType` or `Role`, and existing data silently changes meaning.
- Fix: save names, now, before there is data to keep.

**F8. Small gap in "async end to end".** `OnlineBank.Create` and `ReadAccess` use `File.ReadAllLines` and `File.ReadAllText`. Start-up only. Fix: use the async versions.

**F9. Refusals are recognised by message text.** `App/Words.cs`, `Refusal`, uses `StartsWith` on the library's English sentences. A reworded message turns into an unknown reason; the cases would catch the four known ones. Fix: let the library return a code beside the text.

**F10. Operator commands cannot be run yet, and the README does not say so.** Only the test driver calls day, restart, publish, archive and access. The contract makes them commands on the same computer. This is outside 19A's scope. Fix: state it in `modernization/online/README.md` and name the plan that adds them.

**F11. The batch history limit is inherited.** `App/BusinessDay.cs` passes no space settings, so `Jobs.Post` abends above 91,200 history records, and every restart fails the same way. Unrealistic for the demo. Fix: name it in the README limits.

**F12. qarun.py details.**
- The folder name has one-second resolution, so parallel starts collide and report "mainframe unreachable" (this line is older than the plan). Fix: make the name unique.
- `webtest.py` now decides which port is opened but is not in `RUNNER`, so `runner_sha256` does not cover it. Fix: add it.
- No unit test covers `own_port`, and `docs/RUNBOOK.md` line 248 still says only staging ports are open. Fix: add both.

**F13. The rename is not made durable.** `App/StateFile.cs`, `Save`, flushes the file but not its folder. A power failure right after "recorded" could bring back the previous document: complete, but without that request. The contract lists missing power-failure protection as an MVS limit not to copy. Fix: flush the folder, or document the limit.

## Coverage gaps
- No case stops after requests are taken, during posting or during a restore. I judged these by reading only.
- No case archives before the first day (F1).
- `finish` checks the number first, so sending again under a used number is tested only through `same_number`.
- The host tests do not cover a stop during a running request, or two processes on the same data.

**Can the suites fail?** Yes, by reasoning; I ran no mutations. Posting in recording order breaks case 11, publishing without the balances breaks 08, and dropping the rights check breaks 10. A host listening on all addresses should fail the socket check.

## Not checked
- Anything on MVS: the KICKS cases, the 3270 suites, the c3270 demo and `status.py`.
- The other five modern versions.
- The acceptance run and its evidence.
- `dotnet build` and start exactly as the README describes, on the normal port and data folder.
- Behaviour under a real power failure or a killed process.
