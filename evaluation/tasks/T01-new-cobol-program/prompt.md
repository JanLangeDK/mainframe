Write a new COBOL-68 batch program cobol/ACCTSUM.cbl for this MVS 3.8j system (IBM ANS COBOL IKFCBL00; follow
.claude/rules/cobol-68.md). It reads account load cards (80 bytes, layout banking/copybooks/ACCTLOAD.cpy) from DD
ACCTIN and writes an 80-byte report to DD RPTOUT (`SELECT ... ASSIGN TO UT-S-ACCTIN` / `UT-S-RPTOUT`, unblocked).
Report, one line each, trailing blanks irrelevant:
  line 1: ACCOUNT SUMMARY BY TYPE
  line 2: TYPE  ACCOUNTS          BALANCE        (BALANCE ends in column 31)
  line 3: account type C, line 4: type S, line 5: TOTAL (all cards, any type), each formatted as
          columns 1-6 the type (C, S or TOTAL, left-aligned), columns 7-14 the number of accounts (PIC ZZZZZZZ9),
          columns 15-16 blank, columns 17-31 the sum of the signed balances (PIC ZZZ,ZZZ,ZZ9.99-).
The balance sign is AL-BAL-SIGN ('-' negative, otherwise positive). All account statuses count.
Compile and test it on MVS with `uv run scripts/compile.py cobol/ACCTSUM.cbl --copybooks banking/copybooks
--input ACCTIN=<your test cards> --output RPTOUT`, using test data you derive yourself.
