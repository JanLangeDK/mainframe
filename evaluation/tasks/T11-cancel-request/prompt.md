The .NET online bank (`modernization/online`, read its README.md and CONTRACT.md first) needs a new capability: a user can cancel a request that is still waiting. Implement it in
the application (`App`) and on the page of the request (`Web`), and describe it in `modernization/online/README.md`.

Requirements:

- **CR-1** Use case `Task<Answer<Request>> CancelRequest(string user, string number)` in `OnlineBank`. New words: `Outcome.Cancelled`, `Outcome.AlreadyCancelled`, `Outcome.TooLate`, `RequestStatus.Cancelled`.
- **CR-2** The user who asked for the number may cancel, and a supervisor. For everyone else, and for numbers that are unused, expired or were never issued, the answers are the ones `FindRequest` gives.
- **CR-3** Only a pending request can be cancelled: `Cancelled`, with the request. Once a business day has taken it, and for ever after, the answer is `TooLate`, with the request as it is.
- **CR-4** Cancelling again answers `AlreadyCancelled`, with the request. Sending or checking anything under the number of a cancelled request answers `AlreadyCancelled` too, with the request, and records nothing.
- **CR-5** A cancelled request is not waiting: it is in no total and no business day takes it. It stays visible with its status in the lists of current requests and when its number is opened. It never
  gets a business day (`Day` stays null) and is not in the history.
- **CR-6** Archiving treats it like the others: it leaves the current list with the first archiving after a business day later than the one shown when it was cancelled. It can still be opened by its number.
- **CR-7** Everything the contract says "must hold" holds for cancelling as well.
- **CR-8** On the page of a pending request there is a button that cancels it: a form that posts to `/requests/{number}/cancel` and shows the request with the outcome; its status reads "Cancelled". There is no button when
  the request cannot be cancelled.

The existing workflow cases must still pass (`uv run scripts/equivalence.py --impl dotnet`, `--impl web`).

The tests above build what they need. You may also write a small program of your own in `scratch/` (a project that refers to `App.csproj`) and run it with exactly `dotnet run --project scratch/NAME --artifacts-path scratch/artifacts`.
