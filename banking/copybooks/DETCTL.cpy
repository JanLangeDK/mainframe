       01  DET-REC.
      *    RESULT OF THE DETAIL CHECKS (80 BYTES): BKRACC TO BKREC
           05  DT-DATE                 PIC X(8).
           05  DT-R05                  PIC X.
           05  DT-R06                  PIC X.
      *        P = PASS, F = FAIL
           05  DT-ACCTS                PIC 9(5).
           05  DT-ACCT                 PIC X(10).
           05  DT-EXPECTED             PIC S9(11)V99 COMP-3.
           05  DT-FOUND                PIC S9(11)V99 COMP-3.
      *        ACCOUNTS IN ERROR; THE FIRST: BALANCE EXPECTED AND FOUND
           05  DT-MOVES                PIC 9(5).
           05  DT-KIND                 PIC X(8).
           05  DT-MOVE-ACCT            PIC X(10).
           05  DT-MOVE-SEQ             PIC 9(6).
           05  DT-MOVE-ID              PIC X(12).
      *        MOVEMENTS IN ERROR; THE FIRST: MISSING, EXTRA, DIFFERS OR
      *        REJECT
