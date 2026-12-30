# The .NET online bank

An independent version of the online bank on KICKS, for one computer, with synthetic data. It needs no MVS and never talks to it. What it must do: [CONTRACT.md](CONTRACT.md).
**State (plan 20):** customers, accounts, history and requests can be looked at in the browser. Entering requests, reports and the operator's commands follow.

## Start and stop
```
dotnet build modernization/online/Online.slnx -c Release --artifacts-path modernization/online/artifacts
dotnet modernization/online/artifacts/bin/Web/release/Bank.Web.dll [--port 5080] [--data FOLDER]
open http://localhost:5080                 # the bank; /health answers {"status":"ok"}
```
Ctrl+C stops it. It listens on this computer only, whatever the environment says, and refuses requests that name another site. The first start creates the data from
`tests/banking/base` and `seed/access.json`; later starts keep what is there. Data: `bank.json` in FOLDER, normally `~/Library/Application Support/mainframe-lab-bank`.
To begin again, stop the program and move that folder away.

## Parts
| Folder | What | Knows |
|---|---|---|
| `../banking/csharp/semantic` | rules and batch jobs, the same program as the command line version | nothing else |
| `App` | use cases (`OnlineBank`), models, the document with all data | the batch library |
| `Web` | web program: address and start (`Services/Hosting`), sign-in (`Services/SignIn`), pages (`Pages`, `Services/*Pages`) | `App` |
| `Driver` | test program that plays the workflow cases, with the planned stops | `App` |

- Rules are not written twice: posting, fees, interest, statements, reconciliation and refusals come from the batch library. `App` only decides who may see what and what is published.
- Every use case takes the user and asks for the rights again. Operator commands (business day, restart, publish, archive, access list) take no user: they are not for users.
- All data is one document. A change replaces the file in one step, one writer at a time, so a stop leaves the state before or after it, never between.
- A business day runs the jobs of the batch in their order. Each stage is kept as it is reached, so a stopped day is restarted by the same rules as on MVS.
- Operator commands exist as use cases and are played by the tests; plan 21 gives them a command line.
- No packages: ASP.NET Core is part of .NET. Endpoints are Minimal API; pages are Razor components rendered on the server, without any script.
- You choose a user and there is no password (D-042). The cookie holds only the name; every page asks the use case, and the use case asks for the rights again.

## Tests
`uv run scripts/equivalence.py --impl dotnet` (the cases that KICKS passes too), `uv run scripts/webtest.py` (the running program and the protection of its pages), `uv run scripts/equivalence.py --impl web` (the cases again, as a browser does them), `tests/unit/test_dotnet_boundaries.py` (the layers).
Limits: the whole document is read for every request and written for every change; that is right for a demonstration, not for many users or years of history. A business day may post 91,200 movements, the limit of the batch library.
