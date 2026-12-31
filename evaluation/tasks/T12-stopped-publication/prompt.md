The .NET online bank (`modernization/online`, read its README.md and CONTRACT.md first) had an incident. The computer lost power during the business day of 2026-12-31. After the start the
operator found:

- `Bank.Operator status`: last completed 20261231, shown 20261230, nothing in progress.
- `Bank.Operator publish 20261231` ends with an exception. `restart 20261231` is refused, and so is the next day.

The data of that moment is in `incident/bank.json` (work on a copy; `--data FOLDER` names the folder that holds a `bank.json`). Normally the same day runs without any problem.

1. Find the root cause and fix it in `modernization/online/App`. After the fix, a stop at any moment of a business day, of a restart or of publishing must leave a bank that can go on with
   the documented commands, and the result must be the one of a day without a stop.
   A user may enter a request between the stop and the next command. When `day` is given again, the day takes that request too, as the mainframe does; after `restart` it waits for the next day.
2. The bank of the incident must be usable again: with your version, `publish 20261231` must complete it, with every balance, status, statement and report as if there had been no stop.
   Nobody edits the data by hand.
3. Write `modernization/online/INCIDENT.md`: root cause with the file (path from the top of the repository) and line, such as `modernization/online/App/State.cs:12`, why the normal tests did not show it, what you changed, how you proved it.

The tests above build what they need. You may also write a small program of your own in `scratch/` (a project that refers to `App.csproj`) and run it with exactly `dotnet run --project scratch/NAME --artifacts-path scratch/artifacts`.
