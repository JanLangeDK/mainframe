# How expected results are written

A case starts a small bank, does steps one after the other, and says after every step what must be seen. It knows nothing of how the bank is built. The rules for amounts are deliberately simple; the contract is about running a day again.

```json
{"cases": [{"id": "EX-01", "scenario": "SC-02", "covers": ["RS-01"], "why": "the calculation, in words",
  "start": {"accounts": {"A1": "100.00"}, "customers": ["C1"], "last_closed": "20270101"},
  "steps": [{"do": "open", "date": "20270102", "expect": {"result": "accepted", "progress": "opened"}}]}]}
```
`last_closed` may be empty: a new bank. Days are not checked for gaps here.

## Steps
| `do` | Other fields | Meaning |
|---|---|---|
| `validate` | `date`, `transactions` | list of `{"id", "type": "deposit"/"withdrawal"/"transfer", "account", "to", "amount"}`; all are taken as valid |
| `open` | `date`, `fault`: `"restore point"` | makes the restore point and opens the day |
| `post` | `date`, `direct`: true, `fault` | `direct`: started without the usual procedure. Faults: `"at start"` (after the start is recorded, before any change), `"after N"` (after N whole transactions), `"inside N"` (transaction N is a transfer: taken from one account, not given to the other), `"finish"` (all done, the finish can not be recorded), `"account A2"` (this account can not be updated) |
| `post twice` | `date`, `fault` | two postings at the same time; a fault hits the one that works first; `result` is a list of the two results, in the order of their end |
| `interest` | `date`, `amounts` | adds the given amount to each account named, one history entry each; `fault`: `"after N"` |
| `confirm` | `what`: `balance`, `exceptions`, `statements` | gives one confirmation; statements only at a month end |
| `restore` | `date`, `confirmed`: true, `fault`: `"midway"` | |
| `close` | `date`, `fault`: `"before record"` (stops before anything is recorded), `"history"` (the permanent history can not be saved), `"after history"` (the permanent history was saved, then the closing can not be recorded) | |
| `load` | `fresh`: true, `accounts`, `customers` | the start data |
| `add` | `account`, `amount`, `customer` | a new account and customer appear, in whatever way |
| `damage` | | the record of the last closed day is lost |

Posting: a deposit adds, a withdrawal takes, a transfer does both. An unknown account or an amount above the balance rejects the transaction; no fees, no overdraft.

## What can be expected (each only when named)
| Field | Value |
|---|---|
| `result` | `accepted`, `refused` (by a rule; nothing changed) or `failed` (a fault) |
| `balances` | every account of the bank with its balance: no other account may exist |
| `customers` | every customer |
| `progress` | `none`, `opened`, `posting started`, `posting finished`, `interest started`, `interest finished`, `restore started` |
| `day`, `last_closed` | dates, or empty |
| `confirmations` | list, sorted |
| `history` | history of the day in progress: list of `[id, account, signed amount, balance after]`; for interest the id is `interest` |
| `permanent` | dates with permanent history -> its entries in the same form |
| `rejected` | ids |

Order and form: transactions are posted in the order of the list. A transfer gives two history entries with its id, first the account it is taken from. Interest follows the order of `amounts`. No plus sign. `permanent` starts empty, also when `last_closed` is filled. `add` and `damage` have no result.

After a refusal everything not named must be as before the step. While accounts are half changed after a fault, balances need not be named.
