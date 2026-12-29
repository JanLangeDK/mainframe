       01  HIST-REC.
      *    POSTED MOVEMENT (80 BYTES), ONE GDG GENERATION PER DAY
      *    HI-AMOUNT IS SIGNED: + CREDIT, - DEBIT
           05  HI-DATE                 PIC X(8).
           05  HI-ACCT                 PIC X(10).
           05  HI-SEQ                  PIC 9(6).
           05  HI-TYPE                 PIC X(3).
           05  HI-AMOUNT               PIC S9(9)V99   COMP-3.
           05  HI-BALANCE              PIC S9(11)V99  COMP-3.
           05  HI-TRAN-ID              PIC X(12).
           05  HI-TEXT                 PIC X(24).
           05  HI-LEG                  PIC X.
      *        1 = MAIN MOVEMENT, 2 = TRANSFER CREDIT LEG, 3 = FEE.
      *        INTEREST: HI-SEQ 999999, LEG 1 = INT, LEG 2 = ODI.
           05  FILLER                  PIC X(3).
