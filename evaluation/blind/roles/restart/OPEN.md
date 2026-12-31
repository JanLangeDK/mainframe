# What the contract leaves open

Found by the author of the expected results (2027-01-01). None of it changes what the owner decided, so the contract stays as approved. A build may choose; no case judges the choice.

| Rule | Left open |
|---|---|
| RS-03, RS-17 | when a confirmation may be given, and whether interest withdraws one |
| RS-05, RS-08 | whether interest may be added again after it stopped partway without a restore |
| RS-09, RS-12 | whether the history of the undone posting is still visible between restore and posting |
| RS-11 | whether confirmations are gone after a restore that failed |
| RS-08, RS-23 | a confirmation of a restore where none is needed; a direct start where posting is allowed |
| RS-14, RS-20 | opening without a validation; validating twice; a validation from before a fresh start |
| RS-17 | "month end" is taken as the last calendar day of the month |
| RS-18 | whether a closed day without movements is listed in the permanent history |
| RS-20, RS-22 | how a new bank and a damaged record are told apart: both have no last closed day |

Required, but not visible in the form of the cases; assurance has to read the build for it: the caller is told why (RS-02, RS-07, RS-08, RS-17, RS-20, RS-22), totals of a posting (RS-02, RS-12), the start is recorded before the first change (RS-03).
