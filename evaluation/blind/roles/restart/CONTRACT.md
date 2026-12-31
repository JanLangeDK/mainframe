# Running a business day again: contract (draft)

What allows or prevents that a day is posted again, after it finished or was interrupted, until it is closed.
Taken from the old system's source. Details, sources and test scenarios: `contract.json`.

## Decisions we need from you

**OD-01 May the start data be loaded again while a day is in progress, or after days have been closed?**
Today: always. Accounts go back to the start, but the bank still believes the day was posted or closed.
Options: refuse in both cases / refuse only during a day / allow only as a full new beginning / keep.
If wrong: postings are lost from the accounts and can not be repeated.

**OD-02 When a day is restored, what happens to accounts and customers added after it was opened?**
Today: they stay, while all others go back to the opening of the day.
Options: remove them / keep and list them / refuse the restore until someone has looked.
If wrong: new customers disappear unnoticed, or the bank continues with a mixture of two states.

**OD-03 If one account can not be updated during posting, must the whole posting count as failed?**
Today: we can not tell from the source we have.
Options: yes, restore the day / no, finish the others and report this one.
If wrong: a balance is wrong while the day is reported as finished.

**OD-04 May a day still be restored after it was fully posted, even after customer statements were made?**
Today: yes, until closing, without a warning.
Options: always / with an explicit confirmation / no longer once statements were made.
If wrong: customers hold statements that do not match, or an error found in time can not be undone.

**OD-05 (less urgent) May corrected transactions be brought in when a day is repeated?**
Today: no, the repeat uses the same ones. Keeping this is safe.
Options: keep, and correct on a later day / allow after a restore, with a new validation.
If wrong: known errors must be posted first, or two runs of one day differ without a trace.

## What the new system must do

"Refused" always means: nothing changes and the caller is told why.

Posting
- A day can be posted only while it is in progress and posting has not started since opening or restore (RS-01, RS-02).
- The start is recorded before any account changes (RS-03).
- After an interruption, posting, interest and closing are refused until a restore has completed. Posting never continues from the middle (RS-04).
- Posting counts as finished only when it ran to its end and this was recorded (RS-05).
- Rejected transactions or an empty day do not prevent this (RS-06).
- Two postings can not work at the same time (RS-21).

Restoring
- A restore is possible for the day in progress only (RS-07), today also after posting has finished (RS-08, see OD-04).
- It undoes posting and interest and withdraws all confirmations; the day is as just opened (RS-09).
- Accounts added since opening stay today (RS-10, see OD-02).
- If a restore fails, only another restore helps (RS-11).
- Posting again discards the output of the earlier run (RS-12). The result equals one single posting (RS-13).

Opening
- A day is opened only with a complete restore point (RS-14). It stays the same until the day is closed (RS-15).
- During a day no new transactions can be validated (RS-16, see OD-05).

Closing
- A day can be closed only after posting, interest and all needed confirmations (RS-17).
- A closed day is final: no posting, no restore, no new opening for that date or an earlier one (RS-18).
- If closing fails, the day stays in progress and can be closed again or restored (RS-19).

Other
- Reloading the start data does not change which days are open, posted or closed (RS-20, see OD-01).
- If the record of the last closed day is damaged, everything is refused until it was checked by hand (RS-22).

## Do not copy from the old system
- The check stands in front of posting, not inside it. In the new system no way of posting may avoid it.
- A day can be recorded as closed a moment before its history is safe. The new system does both or neither.

## What we could not see
- Whether staff ever start posting past the check, and whether a procedure forbids it.
- The programs for validation, posting rules, fees, interest, the balance check and the loading of start data.
- Whether the balance check would notice a reload during a day.
- Whether other programs can add or change accounts while a day is in progress.
