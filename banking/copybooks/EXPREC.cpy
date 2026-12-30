       01  EXP-REC.
      *    EXPECTED MOVEMENT (80 BYTES), DERIVED FROM VALID AND POSTREJ
      *    ONLY (BKREXP), CHECKED AGAINST HISTORY AND MASTER (BKRACC)
           05  EX-ACCT                 PIC X(10).
           05  EX-SEQ                  PIC 9(6).
           05  EX-LEG                  PIC X.
      *        AS HI-LEG: 1 = MAIN MOVEMENT, 2 = TRANSFER CREDIT LEG;
      *        0 = ERR
           05  EX-TYPE                 PIC X(3).
      *        AS HI-TYPE; REJ = REJECTED BY POSTING; ERR = A REJECT
      *        THAT IS NOT A VALID TRANSACTION OF THE DAY
           05  EX-AMOUNT               PIC S9(9)V99 COMP-3.
           05  EX-TRAN-ID              PIC X(12).
           05  EX-REASON               PIC X(3).
           05  EX-ALONE                PIC X.
      *        Y = THE TRANSACTION CONCERNS THIS ACCOUNT ONLY
           05  FILLER                  PIC X(38).
