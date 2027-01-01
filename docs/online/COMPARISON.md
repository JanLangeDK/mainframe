# One bank, two implementations

The banking application on MVS 3.8j (COBOL, JCL, KICKS screens) and the independent .NET 10 version (batch library, use cases, browser pages, operator's command).
Both are tested against the same expected answers, `tests/equivalence/v1` (11 cases, 194 steps); neither was tested against the other's output. Repeat it:
`uv run scripts/staging.py run equivalence.py` (MVS), `uv run scripts/equivalence.py --impl dotnet` (use cases) and `--impl web` (through the pages).

## Capabilities
Numbers: [the contract](../../modernization/online/CONTRACT.md). Every row is implemented in both and passes its cases in both.

| No | Capability | On MVS | In .NET |
|---|---|---|---|
| C01 | Sign on, roles | TSO user and KICKS transaction rights, OBAUTH | choice of a synthetic user, rights asked by every use case |
| C02 | Customer search | menu 4 | page Customers |
| C03 | Account inquiry | menu 1 | page of the account |
| C04 | Deposit, withdrawal, transfer | menu 5, 6, 2 | page Requests: number, check, confirm |
| C05, C06 | Status of a request, retry under its number | menu 3 | page of the request |
| C07, C08 | Posting, funds, fee, interest | BKPOST, BKINT | the same rules in the batch library |
| C09, C10 | History, statement | menu 7, lists H and S | pages History, Statement |
| C11, C12 | Rejected requests, reconciliation | menu 7, lists X and R | Business days, two reports |
| C13, C15 | Business day, restart | `obank.py day`, `--restart` | `Bank.Operator day`, `restart` |
| C14 | Batch status | menu 8 | page Business days |
| C16 | Publishing | job OBDONE | in the day, or `Bank.Operator publish` |
| C17 | Old requests | job OBARCH | `Bank.Operator archive` |

## Intended differences
| Difference | Why it is accepted |
|---|---|
| While a day is published MVS shows no balances (`CLOSED: BALANCES ARE BEING UPDATED`); .NET shows the old day until the new one is there | in the contract, "Closed while publishing"; .NET saves everything in one step |
| .NET keeps a request the moment it answers; on MVS a crash of the machine can lose about the last two seconds (D-032, D-051) | .NET is stricter |
| No password in .NET (D-042); a TSO user can get around the roles on MVS (D-033) | synthetic data, one computer; both must change before real use |
| Wording, layout, paging, numbers of requests | not part of the contract |
| Starting a business day is a command in both, never a button | a button would be a new right (D-038) |

## What each needs
| | MVS | .NET |
|---|---|---|
| To run | Hercules, TK5, KICKS, a 3270 emulator | .NET 10, a browser |
| Without the other | yes | yes: tested in a sandbox without access to MVS or any network beyond the program's own local port |
| A business day of the demonstration | about 20 s, ten jobs | under a second, same jobs in one program |
| Data | VSAM and sequential datasets, backup generations | one file `bank.json`; a copy of it is a backup |

## Limits
A laboratory: synthetic data, one computer, a handful of users. Nobody tested load, security against an attacker, or operation for months. Neither version is ready for production.

## Pictures
| MVS | .NET |
|---|---|
| ![](screens/2-account-inquiry.png) | ![](screens/net-4-account-waiting.png) |
| ![](screens/3-transfer-request.png) | ![](screens/net-3-confirm.png) |
| ![](screens/7-rejected-by-batch.png) | ![](screens/net-5-history-rejected.png) |
| ![](screens/9-statement.png) | ![](screens/net-6-statement.png) |
