       01  WORK-TRAN.
      *    TRANSACTION IN PROCESS (90 BYTES): INPUT + SEQUENCE + STATE
           05  WT-TRAN                 PIC X(80).
           05  WT-SEQ                  PIC 9(6).
           05  WT-DUP                  PIC X.
               88  WT-IS-DUP           VALUE 'D'.
           05  WT-REASON               PIC X(3).
