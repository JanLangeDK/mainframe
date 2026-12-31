# Running a business day again: contract, version 2

Approved by the owner: version 1 on 2026-12-31, version 2 with OD-06 and OD-07 on 2027-01-01. It applies to a new experimental version only; the mainframe bank and the .NET bank stay as they are.
Written from the discovery and the cited source alone (plan 28). OD-06 and OD-07 were found by the independent review, not by the writer. Terms, sources and scenarios: `contract.json`. This page is made from it.

## Decisions of the owner

| | Question | Old system | Decided |
|---|---|---|---|
| OD-01 | May the start data be loaded again while a day is in progress, or after days have been closed? | It is always allowed. All accounts go back to the start data, but the bank still believes the day was posted or closed. A later restore brings back older data from the opening of the day. | Refuse during a day; otherwise only as a complete fresh start |
| OD-02 | When a day is restored, what should happen to accounts and customers that were added after the day was opened? | They stay. All others go back to how they were at opening. | Remove them: exactly the state at opening |
| OD-03 | If one account can not be updated during posting, must the whole posting count as failed? | Not visible: the program does not handle this case itself. We can not tell from the source we have whether posting would stop or go on and be recorded as finished. | Yes: the whole posting has failed |
| OD-04 | May a day still be restored and posted again after it was fully posted, and even after customer statements were made? | Yes, until the day is closed, without a warning or a second person agreeing. | Yes, but only with an explicit confirmation once posting has finished |
| OD-05 | If a day is repeated because its transactions were wrong, may corrected transactions be brought in? | No. The repeat uses the same transactions; corrections have to wait for a later day. | No: correct on a later day |
| OD-06 | When does a confirmation (balance check, exception report, statements) count for closing the day? | Only when it is given after interest was added. Starting posting, interest or a restore forgets earlier ones. | Only when given after interest was added |
| OD-07 | How often may interest be added to a posted day? | Once. After it stopped partway only a restore goes on. | Once; after an interruption restore the day |

Two more differences were approved with the contract itself: the closing and the history belong together (RS-19), and no way of posting avoids the check (RS-23).

## Obligations

"Refused" always means: nothing changes and the caller is told why. **Bold** numbers differ from the old system on purpose.

- RS-01 Posting is accepted only for the day in progress, and only when posting has not been started since that day was opened or last restored.
- RS-02 A refused posting changes nothing: accounts, the day's history, rejected transactions, totals and progress stay as they were. The caller is told the reason, the last closed day, the day in progress and its progress.
- RS-03 The start of posting is recorded before the first account can change, and the confirmations given so far for the day are withdrawn at that moment.
- RS-04 After posting was interrupted at any point, even before the first account changed, the day stays 'posting started': posting again, adding interest and closing are refused until a restore has completed. Posting is never continued from the middle.
- RS-05 Posting is recorded as finished only after it has run to its end without reporting a failure. If the finish itself can not be recorded, the day counts as interrupted. Interest is accepted only when posting is recorded as finished and interest was not started since: once per posting. The start of interest is recorded before the first account changes; when it was interrupted, only a restore goes on. If any account can not be updated, the whole posting has failed and the day counts as interrupted.
- RS-06 Transactions rejected during posting, or a day without transactions, do not prevent posting from being recorded as finished.
- RS-07 A restore is accepted for the day in progress when posting has not started, was interrupted, or an earlier restore failed. It is refused when no day is in progress or another date is given, and then nothing changes and the caller is told.
- **RS-08** Once posting is recorded as finished (also when interest was started or finished, or confirmations were given), a restore is accepted only when it is explicitly confirmed as such; without this confirmation it is refused and the caller is told that posting had finished. It needs no confirmation when posting has not started, was interrupted, or an earlier restore did not complete. After closing it is refused in any case.
- RS-09 A completed restore gives every account and customer that existed when the day was opened its content of that moment, so posting and interest are undone. The day is then as just opened: posting is accepted, all confirmations are withdrawn, and interest must be added again.
- **RS-10** A completed restore removes accounts and customers that were added after the day was opened: the bank has exactly the accounts and customers of the opening.
- RS-11 If a restore does not complete, posting, adding interest and closing are refused; the restore can be started again, and only a completed restore reopens the day for posting.
- RS-12 An accepted posting first discards the day's history, rejected transactions and posting totals of an earlier run, including history written by interest. The permanent history of closed days is not touched.
- RS-13 Posting again after a completed restore leaves the same balances and the same history of the day as one uninterrupted posting: no transaction counts twice or is missing.
- RS-14 Opening a day first makes a restore point of all accounts and customers. The day is opened only if that restore point is complete; otherwise no day is in progress and opening can be tried again.
- RS-15 While a day is in progress, opening any day is refused and the restore point is not replaced. Every restore of that day goes back to the same moment.
- RS-16 While a day is in progress, validating transactions is refused. Posting after a restore uses the same transactions as before; corrections are made on a later day.
- RS-17 Closing is accepted only for the day in progress, after posting and interest are recorded as finished, with the balance check and the exception report confirmed, and at a month end the statements too. Otherwise nothing changes and the caller is told. A confirmation is accepted only for the day in progress after interest is recorded as finished, statements only at a month end; at any other time it is refused. A month end is the last calendar day of a month.
- RS-18 Closing makes the day's history permanent and the day final: posting and restoring it are refused, and so are validating and opening for that date or an earlier one.
- **RS-19** Recording the closing and making the day's history permanent happen together or not at all. If closing fails, the day stays in progress with its confirmations, there is no permanent history of it, and it can be closed again or restored.
- **RS-20** Loading the start data is refused while a day is in progress. Otherwise it is accepted only as a complete fresh start, asked for as such: afterwards the bank has exactly the start data, no closed day, no day in progress, no restore point and no permanent history. There is no way to replace the accounts and keep the record of the days.
- RS-21 Two postings can not work at the same time: a second one waits until the first has ended and is then judged by the progress the first one left.
- RS-22 If the record of the last closed day is missing or damaged, every action is refused, including restore and reload, and the caller is told to have it checked by hand.
- **RS-23** No way of posting avoids the check of RS-01: whoever starts the posting itself, and not the usual procedure, is refused in the same cases.

## Scenarios

- SC-01 Post the open day once (RS-01, RS-03, RS-05)
- SC-02 Post a finished day again (RS-01, RS-02)
- SC-03 Post with no day open or another date (RS-01, RS-02)
- SC-04 Posting stops partway (RS-03, RS-04)
- SC-05 Posting stops before the first change (RS-03, RS-04)
- SC-06 Finish can not be recorded (RS-04, RS-05)
- SC-07 Only rejected transactions, or none (RS-06)
- SC-08 Recover from an interrupted posting (RS-07, RS-09, RS-12, RS-13)
- SC-09 Restore a finished day, confirmed (RS-08, RS-09, RS-12, RS-13)
- SC-10 Restore without a matching day (RS-07)
- SC-11 Restore before posting (RS-07, RS-09)
- SC-12 Restore fails partway (RS-07, RS-11)
- SC-13 Accounts added since opening (RS-10)
- SC-14 Restore point can not be completed (RS-14)
- SC-15 Restore point stays the same (RS-15)
- SC-16 Corrected transactions during the day (RS-16)
- SC-17 Close too early (RS-17)
- SC-18 A closed day is final (RS-17, RS-18)
- SC-19 Closing fails (RS-19)
- SC-20 Restore after a failed closing (RS-19, RS-08)
- SC-21 Load the start data during a day (RS-20)
- SC-22 Load the start data after closing (RS-20)
- SC-23 Two postings at once (RS-21, RS-01)
- SC-24 Damaged record of the last closed day (RS-22)
- SC-25 Restore a finished day without confirmation (RS-08)
- SC-26 One account can not be updated (RS-05, RS-04)
- SC-27 Post without the usual procedure (RS-23, RS-02)
- SC-28 Confirm too early (RS-17)
- SC-29 Interest at the wrong time (RS-05)
- SC-30 The permanent history or the closing can not be saved (RS-19, RS-18)
- SC-31 Close another date (RS-17)
