# What the contract leaves open

Found by the author of the expected results (2027-01-01). Two more points of this list turned out to be decisions for the owner (independent review) and were decided: OD-06 and OD-07 in the contract. For the rest a build may choose; no case may judge the choice.

| Rule | Left open |
|---|---|
| RS-09, RS-12 | whether the history of the undone posting is still visible between restore and posting |
| RS-11 | whether confirmations are gone after a restore that failed |
| RS-08, RS-23 | a confirmation of a restore where none is needed; a direct start where posting is allowed |
| RS-14, RS-20 | opening without a validation; validating twice; a validation from before a fresh start |
| RS-17 | giving the same confirmation twice |
| RS-17, RS-18 | what confirmations and history show when no day is in progress |
| RS-18 | whether a closed day without movements is listed in the permanent history |
| RS-20, RS-22 | how a new bank and a damaged record are told apart: both have no last closed day |

How to read it, where a sentence could be read in two ways:
- RS-08: after a restore that failed, the next one needs no confirmation, also when posting had finished before. The second sentence decides.
- RS-05: an account that can not be updated during interest interrupts it like any other reason (see the term "interrupted"). Interest, like every action of a day, is for the day in progress only.
- RS-03: confirmations are withdrawn at the start of posting, but under RS-17 none can exist then.

Outside this contract: what a balance check looks at, and that a later check that fails withdraws an earlier confirmation (in the existing banks the last run counts; the form of the cases knows only confirmations that are given). A bank for real use needs that rule. Also outside: opening a day needs validated transactions of the same date and may not skip a month end. These two are rules of the existing banks about opening, not about running again.

Required, but not visible in the form of the cases; assurance has to read the build for it: the caller is told why (RS-02, RS-07, RS-08, RS-17, RS-20, RS-22), totals of a posting (RS-02, RS-12), the start of posting and of interest is recorded before the first change (RS-03, RS-05), the content of a customer after a restore (RS-09: the form holds names only), two postings that really overlap (RS-21).
