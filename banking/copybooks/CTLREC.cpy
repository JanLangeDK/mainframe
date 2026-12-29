       01  CTL-REC.
      *    CONTROL TOTALS, ONE RECORD PER JOB AND DATE (80 BYTES)
           05  CT-JOB                  PIC X(8).
           05  CT-DATE                 PIC X(8).
           05  CT-COUNT                PIC 9(7) OCCURS 4 TIMES.
           05  CT-AMOUNT               PIC S9(13)V99 COMP-3
                                       OCCURS 2 TIMES.
           05  CT-REMAINDER            PIC S9(7)V9(6) COMP-3.
      *        BKINT ONLY: SUB-CENT INTEREST DISCARDED (BR-R04)
           05  FILLER                  PIC X(13).
