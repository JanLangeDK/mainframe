       01  ACCT-REC.
      *    ACCOUNT MASTER (VSAM KSDS, 120 BYTES, KEY AC-NO AT OFFSET 1)
           05  AC-FLAG                 PIC X.
           05  AC-NO                   PIC X(10).
           05  AC-CUST-ID              PIC X(8).
           05  AC-TYPE                 PIC X.
               88  AC-CURRENT          VALUE 'C'.
               88  AC-SAVINGS          VALUE 'S'.
           05  AC-STATUS               PIC X.
               88  AC-ACTIVE           VALUE 'A'.
           05  AC-BALANCE              PIC S9(11)V99  COMP-3.
           05  AC-OD-LIMIT             PIC S9(7)V99   COMP-3.
           05  AC-CR-RATE              PIC SV9(5)     COMP-3.
           05  AC-OD-RATE              PIC SV9(5)     COMP-3.
           05  AC-ACC-CR               PIC S9(9)V9(6) COMP-3.
           05  AC-ACC-DR               PIC S9(9)V9(6) COMP-3.
           05  AC-STMT-OPEN            PIC S9(11)V99  COMP-3.
           05  AC-LAST-ACT             PIC X(8).
           05  AC-FEE-DATE             PIC X(8).
           05  FILLER                  PIC X(42).
