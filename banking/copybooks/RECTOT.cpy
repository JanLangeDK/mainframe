       01  REC-TOTALS.
      *    RECONCILIATION INPUTS: RECOMPUTED FROM DATA (BKREC) AND
      *    REPORTED BY THE JOBS (CONTROL FILES), PLUS CHECK RESULTS.
           05  RT-DATE                 PIC X(8).
           05  RT-BAL-BEFORE           PIC S9(13)V99 COMP-3.
           05  RT-BAL-AFTER            PIC S9(13)V99 COMP-3.
      *    FROM WORK.HIST: POSTING (SEQ < 999999) AND INTEREST
           05  RT-HP-COUNT             PIC 9(7).
           05  RT-HP-CREDITS           PIC S9(13)V99 COMP-3.
           05  RT-HP-DEBITS            PIC S9(13)V99 COMP-3.
           05  RT-HI-COUNT             PIC 9(7).
           05  RT-HI-CREDITS           PIC S9(13)V99 COMP-3.
           05  RT-HI-DEBITS            PIC S9(13)V99 COMP-3.
      *    FROM THE CONTROL FILES (DATE = DATE OF THE CONTROL RECORD)
           05  RT-VAL-DATE             PIC X(8).
           05  RT-VAL-READ             PIC 9(7).
           05  RT-VAL-VALID            PIC 9(7).
           05  RT-VAL-REJECTED         PIC 9(7).
           05  RT-POST-DATE            PIC X(8).
           05  RT-POST-POSTED          PIC 9(7).
           05  RT-POST-REJECTED        PIC 9(7).
           05  RT-POST-HISTORY         PIC 9(7).
           05  RT-POST-CREDITS         PIC S9(13)V99 COMP-3.
           05  RT-POST-DEBITS          PIC S9(13)V99 COMP-3.
           05  RT-INT-DATE             PIC X(8).
           05  RT-INT-HISTORY          PIC 9(7).
           05  RT-INT-CREDITS          PIC S9(13)V99 COMP-3.
           05  RT-INT-DEBITS           PIC S9(13)V99 COMP-3.
           05  RT-INT-REMAINDER        PIC S9(7)V9(6) COMP-3.
      *    RESULTS: 'P' PASS, 'F' FAIL
           05  RT-R01                  PIC X.
           05  RT-R02                  PIC X.
           05  RT-R03                  PIC X.
