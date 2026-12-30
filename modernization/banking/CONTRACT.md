# Modern banking implementations: execution contract

Every modern implementation of the banking batch system (Phase F) is a command-line program that runs one legacy
job per call. `scripts/banktest.py --impl NAME` replays the same test cases as on MVS (tests/banking/*/case.json)
through it, with the same scheduler rules (`scripts/mflib/chain.py`: order, month end, restart, RC limits), and
compares every report, return code and abend with the hand-derived expected files and the QA-approved golden
masters (tests/golden/). Implementations are registered in `implementations.json` (`run`, optional `build`).

## Call
    CMD JOB --data DIR [--date YYYYMMDD] [--set KEY=VALUE]... [--file KEY=PATH]...

- `JOB`: BKINIT, BKLOADM, BKVAL, BKBKUP, BKPOST, BKINT, BKREC, BKSTM, BKEXC, BKCOMIT, BKREST, BKDUMP, BKHLIST
  (same names, inputs and semantics as banking/jcl/*.jcl).
- `--data DIR`: the implementation's own persistent data (any file format). The runner gives each case a fresh
  directory and calls BKINIT then BKLOADM first, as on MVS.
- `--date`: the business date card ({DATE} in the JCL). BKSTM uses its first 6 characters (YYYYMM).
- `--file`: TRANSACTIONS (BKVAL; missing = no records), ACCOUNTS and CUSTOMERS (BKLOADM): text files, one
  80-column card per line, as the instream data on MVS.
- `--set`: HIST for BKHLIST (`HIST(0)`, `HIST(-n)`, `HIST` = every generation newest first, `WORK.HIST`);
  HISTSPC for BKPOST (default `(TRK,(30,30))`), see "Fault injection".

## Result
- stdout: the job's report (the `SYSOUT=Z` text), exactly; nothing when the job prints none (BKBKUP, BKREST,
  BKCOMIT, BKINIT) or abends before writing it. Lines end without trailing blanks.
- exit status: the highest return code of the job's steps that ran (0, 4, 8, 12, 16).
- stderr, one per line: `ABEND STEP:CODE` (e.g. `ABEND POST:SD37`) and `NOT EXECUTED STEP` (a step skipped by its
  COND, e.g. after a refused guard). Every other stderr line is operator/diagnostic text (legacy DISPLAY output).
- The runner maps these like MVS evidence (scripts/mflib/jobs.exit_code): abend or skipped step = exit 2,
  RC above the limit = exit 1, else 0.

## Data semantics to preserve (all from the legacy system, BR-xxx in docs/banking/REQUIREMENTS.md)
- Datasets and their lifetimes: WORK.VALID/VALREJ/VALCTL rewritten by BKVAL only when it is not refused; BKPOST
  deletes then recreates WORK.HIST/POSTREJ/POSTCTL; BKINT deletes INTCTL and appends to WORK.HIST; BKCOMIT copies
  WORK.HIST to a new history generation and does not delete it; backups and history are generation groups
  (5 and 40 kept); BKREST replaces master records from the newest backups.
- Stage of the day in progress (BR-O05), kept with the control record (last completed date, day in progress):
  BKBKUP sets OPENED when it opens the day. BKPOST: refused unless the date is the day in progress and the stage is OPENED; sets POSTING before it
  deletes or changes anything and POSTED at its normal end. BKINT: the same with POSTED, INTEREST, INTDONE. BKREST: sets RESTORE after its
  date check, OPENED after a complete restore. BKCOMIT clears date and stage; it does not look at the stage. A refusal is exit status 16, no
  stdout, no data changed, `BKCTL FUNCTION DATE REFUSED: reason` on stderr (reason for a wrong stage: `OUT OF ORDER OR ALREADY RUN: SEE
  BR-O05`) and one `NOT EXECUTED STEP` line for each skipped step: BKPOST CLEAN POST DONE, BKINT CLEAN INT DONE, BKREST RESTORE REOPEN. After an
  abend in POST the stage stays POSTING, and DONE is not executed. A control record without a stage counts as "not OPENED".
- Mainframe collating sequence (EBCDIC) for every sort and comparison of text keys.
- Decimal arithmetic exactly as R1-R3; edited report fields as in the COBOL pictures.

## Fault injection
`HISTSPC=(TRK,(p,s))` limits WORK.HIST in BKPOST to (p + 15 x s) x 190 records (an emulation of the 3350 track
capacity for 800-byte blocks, not a measurement); one more history record ends the job with `ABEND POST:SD37`.
State after an abend may differ from MVS (where masters are partly updated); the restart (BKREST + chain from
BKPOST) must still give the uninterrupted results (BR-O04), which the volume_restart case checks.
