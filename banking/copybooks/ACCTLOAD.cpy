       01  ACCT-LOAD.
      *    ACCOUNT LOAD CARD (80 BYTES, DISPLAY, TEST DATA)
           05  AL-NO                   PIC X(10).
           05  AL-CUST-ID              PIC X(8).
           05  AL-TYPE                 PIC X.
           05  AL-STATUS               PIC X.
           05  AL-BAL-SIGN             PIC X.
           05  AL-BALANCE              PIC 9(11)V99.
           05  AL-OD-LIMIT             PIC 9(7)V99.
           05  AL-CR-RATE              PIC V9(5).
           05  AL-OD-RATE              PIC V9(5).
           05  AL-ACC-CR               PIC 9(3)V9(6).
           05  AL-ACC-DR               PIC 9(3)V9(6).
           05  AL-LAST-ACT             PIC X(8).
           05  FILLER                  PIC X.
