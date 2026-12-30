       01  RPT-REC.
      *    LINE OF AN ONLINE REPORT (VSAM KSDS REPORTS, 120 BYTES, KEY
      *    AT OFFSET 1, 26 BYTES). WRITTEN BY OBPUB ONLY, READY TO SHOW
           05  RP-FLAG                 PIC X.
           05  RP-KEY.
               10  RP-GROUP.
                   15  RP-ACCT         PIC X(10).
      *                ZEROS FOR KINDS X AND R
                   15  RP-KIND         PIC X.
      *                H HISTORY   S STATEMENT   X EXCEPTIONS OF A DAY
      *                R RECONCILIATION OF A DAY
               10  RP-NEWEST           PIC 9(8).
      *            99999999 - DATE, SO THE NEWEST DAY COMES FIRST
               10  RP-LINE             PIC 9(7).
           05  RP-USER                 PIC X(8).
      *        REJECTED ONLINE REQUEST: ITS OWNER, ELSE BLANK
           05  RP-TEXT                 PIC X(78).
           05  FILLER                  PIC X(7).
