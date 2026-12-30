# The .NET bank beside the mainframe, 10 minutes

The same steps and the same figures as [the mainframe demonstration](../../docs/online/PRESENTER.md) (`tests/online/demo.json`). Each bank has its own data; neither knows the other.
This page is also a test: `uv run scripts/webtest.py demo`.

## Before
```
dotnet build modernization/online/Online.slnx -c Release --artifacts-path modernization/online/artifacts
D=$(mktemp -d)                                     # fresh data; your normal data is not touched
dotnet modernization/online/artifacts/bin/Web/release/Bank.Web.dll --data $D &
sleep 3; open http://localhost:5080
```

## The walkthrough
| No | On the page | Show | Say |
|---|---|---|---|
| 1 | Choose **teller** | Customers | Same bank, other century. No password: a demonstration on one computer |
| 2 | Search `ANNA` | Two accounts, her address | Option 4 on the 3270 screen |
| 3 | Open `0000001001` | Posted balance 1,500.00, nothing waiting | Posted and waiting are two things here too |
| 4 | In the address line change the account to `0000003001` | "does not exist or is not one of yours" | The rule is in the application, not in the menu |
| 5 | Requests, **Deposit**: `0000001001`, `100`, Check, Confirm. **Withdrawal**: `0000001001`, `25` | Number, Pending | Reload the last page: "already recorded", not a second withdrawal |
| 6 | **Withdrawal** `0000002001`, `5000` | Pending | Accepted now, the business day decides about funds |
| 7 | **Transfer** `0000001001` to `0000001002`, `100.50`; open `0000001001` | Still 1,500.00; out 125.50, in 100.00 | The same figures as on the mainframe |
| 8 | In the terminal: `dotnet modernization/online/artifacts/bin/Operator/release/Bank.Operator.dll day 20261231 --data $D` | `completed`, under a second | Same jobs, same order, same checks. The operator's command, not a button |
| 9 | `0000001001` History; `0000002001` History; `0000001002` Statement | Three movements; Rejected: P03; closing balance 25,102.22 | One day of interest, 1.72, to the cent |
| 10 | Sign out, choose **supervisor**, Business days, Reconciliation | 2026-12-31, every check PASS | The proof is computed by the same rules |

At the end, in both banks: 1001 1,474.50, 1002 25,102.22, 2001 50.00, 3001 1,000.00.

**A stop, if there is time:** run the next day (`day 20270104`) and press Ctrl+C at once. Business days shows the stage; `restart 20270104` goes on, or `day 20270104` when it had not begun.

## What it is not
It is a demonstration with invented data for one computer: no real sign-in, no encryption, no database, no many users. It proves that the rules of the mainframe were carried over, nothing more.
