       01  AUTH-COMM.
      *    QUESTION TO OBAUTH AND ITS ANSWER (30 BYTES). THE USER IS THE
      *    TSO USER OF THE TASK, NEVER A FIELD OF THE CALLER.
           05  AU-ACCT                 PIC X(10).
      *        ACCOUNT TO SEE OR TO DEBIT, BLANK: NONE
           05  AU-OWNER                PIC X(8).
      *        USER A REQUEST BELONGS TO, BLANK: NONE
           05  AU-ANSWER               PIC X.
      *        Y ALLOWED   N REFUSED   X NOT KNOWN, FILE NOT AVAILABLE
           05  AU-ROLE                 PIC X.
           05  FILLER                  PIC X(10).
