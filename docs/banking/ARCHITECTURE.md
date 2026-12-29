# Banking batch system — legacy architecture (as built, Phase C)

COBOL-68 (IKFCBL00) and JCL on MVS 3.8j. Rules: docs/banking/REQUIREMENTS.md (BR-xxx). Decisions: D-012..D-016.
Business rules live in small subprograms (`BK?RULE`, BKDATE, BKPFEE, BKETEXT); main programs do the I/O.

## Datasets (all `HERC02.BANK.*`, created by `bank.py reset` + BKINIT + BKLOADM)
| Dataset | Organisation | Record | Written by | Read by |
|---|---|---|---|---|
| ACCTMAST | VSAM KSDS, key 10 @1, TSO001 | ACCTREC 120 | BKLOADM, BKPOST, BKINT, BKSTM, BKREST | all daily jobs |
| CUSTMAST | VSAM KSDS, key 8 @1, TSO001 | CUSTREC 200 | BKLOADM, BKREST | BKSTM, BKDUMP |
| ACCTBK / CUSTBK | GDG (5), FB 120 / 200 | ACCTREC / CUSTREC | BKBKUP | BKREST, BKREC (ACCTBK(0)) |
| HIST | GDG (40), FB 80, one generation per completed day (+ empty day 0) | HISTREC | BKCOMIT | BKSTM (all generations), BKHLIST |
| SYSCTL | PS FB 80 | last completed date (cols 1-8) | BKCOMIT | BKVAL (BR-O02) |
| WORK.VALID / VALREJ | PS FB 90 | WORKTRN | BKVAL | BKPOST / BKEXC |
| WORK.HIST | PS FB 80 | HISTREC | BKPOST (new), BKINT (DISP=MOD) | BKREC, BKSTM, BKCOMIT |
| WORK.POSTREJ | PS FB 90 | WORKTRN | BKPOST | BKEXC |
| WORK.VALCTL / POSTCTL / INTCTL | PS FB 80 | CTLREC | BKVAL / BKPOST / BKINT | BKREC |
| LOADLIB | PDS, RECFM U | load modules | `bank.py build` | STEPLIB of every job |

Daily input: TRANIN instream cards (TRANREC, 80 bytes, EBCDIC). COBOL reaches VSAM through the ISAM interface
(`DA-I-`), so keys start at offset 1 (see .claude/rules/cobol-68.md).

## Daily chain (BR-O01, `scripts/mflib/chain.py`, one job at a time, next only if RC <= 4)
| Job | Programs (rule subprograms) | Purpose |
|---|---|---|
| BKVAL | BKVSEQ, SORT, BKVDUP, SORT, BKVAL (BKVRULE, BKDATE) | number, mark duplicates, validate; refuse a completed date (RC 16) |
| BKBKUP | IDCAMS REPRO | back up both masters to new GDG generations (restart point) |
| BKPOST | BKPOST (BKPRULE, BKPFEE) | post in input order; WORK.HIST, rejects, control totals |
| BKINT | BKINT (BKIRULE, BKDATE) | accrual; month end: capitalise INT/ODI |
| BKREC | BKREC (BKRRULE) | reconciliation gate, RC 8 stops the chain |
| BKSTM | SORT (all HIST generations + WORK.HIST), BKSTM | month end only: statements, RC 8 if closing != master |
| BKEXC | SORT, BKEXC (BKETEXT) | exception report of all rejects |
| BKCOMIT | IEBGENER x2 | WORK.HIST -> HIST(+1); date -> SYSCTL (the day becomes permanent) |

Restart (BR-O03, `bank.py day DATE --restart`): BKREST (REPRO REPLACE from the newest backups), then BKPOST..BKCOMIT.
Nothing is permanent before BKCOMIT, so a failed day leaves no history (D-016).

## Utilities and test support
BKLOADM (load masters from readable cards), BKDUMP (masters at full precision), BKHLIST (history listing),
BKINIT (GDG bases, model DSCBs, empty SYSCTL, day-0 history). `scripts/banktest.py` runs tests/banking/*/case.json.

## Known limitations (v1)
- Accounts and customers are never added or removed (BKREST relies on this: REPRO REPLACE).
- A failure inside BKCOMIT (between its two steps) needs the manual check in the RUNBOOK.
- Reconciliation checks totals, not individual records; a compensating pair of errors would pass.
- Reject records written before an abend have no end-of-file mark; the restart recreates them (CLEAN steps).
