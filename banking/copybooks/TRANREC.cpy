       01  TRAN-REC.
      *    DAILY TRANSACTION INPUT (80 BYTES), REQUIREMENTS SECTION 3
           05  TR-ID                   PIC X(12).
           05  TR-DATE                 PIC X(8).
           05  TR-TYPE                 PIC X(3).
           05  TR-ACCT                 PIC X(10).
           05  TR-TO-ACCT              PIC X(10).
           05  TR-AMOUNT-X             PIC X(11).
           05  TR-AMOUNT REDEFINES TR-AMOUNT-X PIC 9(9)V99.
           05  TR-CHANNEL              PIC X(2).
           05  TR-TEXT                 PIC X(24).
