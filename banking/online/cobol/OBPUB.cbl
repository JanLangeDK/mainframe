       IDENTIFICATION DIVISION.
       PROGRAM-ID. OBPUB.
      * MAKES THE LINES THAT THE ONLINE HISTORY SHOWS (D-037) FROM WHAT
      * THE BATCH DAY WROTE: ITS HISTORY, THE EXCEPTION REPORT (ALSO THE
      * SOURCE OF THE REJECTS: VALREJ MAY BE OF THE NEXT DAY ALREADY)
      * AND THE STATEMENTS OF A MONTH END. CALCULATES NOTHING. STEP OF
      * OBDONE; THE SAME DAY AGAIN GIVES THE SAME LINES.
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT DATE-IN  ASSIGN TO UT-S-BKDATE.
           SELECT HIST-IN  ASSIGN TO UT-S-HIST.
           SELECT STMT-IN  ASSIGN TO UT-S-STMT.
           SELECT EXC-IN   ASSIGN TO UT-S-EXCEPT.
           SELECT REC-IN   ASSIGN TO UT-S-RECON.
           SELECT LINE-OUT ASSIGN TO UT-S-LINES.
           SELECT PEND-R   ASSIGN TO DA-I-PENDING
               ACCESS IS RANDOM
               RECORD KEY IS PN-ID OF PEND-R-REC
               NOMINAL KEY IS WS-KEY.
       DATA DIVISION.
       FILE SECTION.
       FD  DATE-IN  LABEL RECORDS ARE OMITTED
           RECORD CONTAINS 80 CHARACTERS.
       01  DATE-CARD.
           05  DC-DATE                 PIC X(8).
           05  FILLER                  PIC X(72).
       FD  HIST-IN  LABEL RECORDS ARE STANDARD
           BLOCK CONTAINS 10 RECORDS
           RECORD CONTAINS 80 CHARACTERS.
       01  HIST-IN-REC                 PIC X(80).
       FD  STMT-IN  LABEL RECORDS ARE STANDARD
           RECORD CONTAINS 120 CHARACTERS.
       01  STMT-REC                    PIC X(120).
       FD  EXC-IN   LABEL RECORDS ARE STANDARD
           RECORD CONTAINS 120 CHARACTERS.
       01  EXC-REC                     PIC X(120).
       FD  REC-IN   LABEL RECORDS ARE STANDARD
           RECORD CONTAINS 80 CHARACTERS.
       01  REC-REC                     PIC X(80).
       FD  LINE-OUT LABEL RECORDS ARE STANDARD
           BLOCK CONTAINS 10 RECORDS
           RECORD CONTAINS 120 CHARACTERS.
       01  LINE-REC                    PIC X(120).
       FD  PEND-R   LABEL RECORDS ARE STANDARD
           RECORD CONTAINS 120 CHARACTERS.
       01  PEND-R-REC COPY PENDREC.
       WORKING-STORAGE SECTION.
       01  RPT-REC COPY RPTREC.
       01  PEND-REC COPY PENDREC.
       01  HIST-REC COPY HISTREC.
       01  TRAN-REC COPY TRANREC.
       01  WS-BUS-DATE                 PIC 9(8).
       01  WS-BUS-DATE-R REDEFINES WS-BUS-DATE.
           05  WS-BUS-MONTH            PIC X(6).
           05  FILLER                  PIC XX.
       01  WS-KEY                      PIC X(12).
       01  WS-EOF                      PIC X.
       01  WS-LEG                      PIC 9.
       01  WS-SEQ                      PIC 9(6).
       01  WS-LINES                    PIC 9(7) VALUE ZERO.
       01  WS-NO                       PIC 9(7).
       01  WS-CURRENT                  PIC X.
      *        Y THE REPORT BEING READ IS OF THIS DAY OR MONTH
      *    MOVEMENT, LAID OUT LIKE A LINE OF THE STATEMENT
       01  MOVE-LINE.
           05  ML-DATE                 PIC X(8).
           05  FILLER                  PIC X VALUE SPACE.
           05  ML-TYPE                 PIC X(3).
           05  FILLER                  PIC X VALUE SPACE.
           05  ML-ID                   PIC X(12).
           05  FILLER                  PIC X VALUE SPACE.
           05  ML-TEXT                 PIC X(20).
           05  ML-AMOUNT               PIC -ZZZ,ZZZ,ZZ9.99.
           05  ML-BALANCE              PIC -Z,ZZZ,ZZZ,ZZ9.99.
           05  ML-WHY REDEFINES ML-BALANCE PIC X(17).
       01  WS-REJ-TEXT.
           05  FILLER                  PIC X(9) VALUE 'REJECTED '.
           05  RJ-REASON               PIC X(3).
      *    A LINE OF BKSTM AND ITS THREE LAYOUTS
       01  ST-LINE.
           05  ST-HEAD                 PIC X(25).
           05  ST-MONTH                PIC X(6).
           05  FILLER                  PIC X(89).
       01  ST-ACCOUNT REDEFINES ST-LINE.
           05  SA-LABEL                PIC X(18).
           05  SA-ACCT                 PIC X(10).
           05  FILLER                  PIC X(18).
           05  FILLER                  PIC X(74).
       01  ST-BALANCE REDEFINES ST-LINE.
           05  SB-LABEL                PIC X(15).
           05  SB-BLANK                PIC X(46).
           05  FILLER                  PIC X(13).
           05  SB-VALUE                PIC X(17).
           05  FILLER                  PIC X(29).
       01  ST-MOVE REDEFINES ST-LINE.
           05  SM-DATE                 PIC X(8).
           05  FILLER                  PIC X.
           05  SM-SEQ                  PIC X(6).
           05  FILLER                  PIC X.
           05  SM-TYPE                 PIC X(3).
           05  FILLER                  PIC X.
           05  SM-ID                   PIC X(12).
           05  FILLER                  PIC X.
           05  SM-TEXT                 PIC X(20).
           05  FILLER                  PIC X(5).
           05  SM-AMOUNT               PIC X(15).
           05  FILLER                  PIC X.
           05  SM-RUNNING              PIC X(17).
           05  FILLER                  PIC X(29).
      *    THE SAME FOR THE SCREEN, 78 WIDE
       01  SCREEN-LINE.
           05  SL-LEFT                 PIC X(46).
           05  SL-PERIOD               PIC X(15).
           05  SL-VALUE                PIC X(17).
       01  SCREEN-MOVE REDEFINES SCREEN-LINE.
           05  XM-DATE                 PIC X(8).
           05  FILLER                  PIC X.
           05  XM-TYPE                 PIC X(3).
           05  FILLER                  PIC X.
           05  XM-ID                   PIC X(12).
           05  FILLER                  PIC X.
           05  XM-TEXT                 PIC X(20).
           05  XM-AMOUNT               PIC X(15).
           05  XM-RUNNING              PIC X(17).
       01  WS-PERIOD.
           05  FILLER                  PIC X(9) VALUE '  PERIOD '.
           05  WP-MONTH                PIC X(6).
      *    A LINE OF BKEXC
       01  EX-LINE.
           05  EX-REASON.
               10  EX-CODE             PIC X(3).
               10  FILLER              PIC X(26).
           05  FILLER                  PIC X.
           05  EX-SEQ                  PIC X(6).
           05  FILLER                  PIC X.
           05  EX-TRAN                 PIC X(80).
           05  FILLER                  PIC X(3).
       01  EX-HEAD REDEFINES EX-LINE.
           05  FILLER                  PIC X(32).
           05  EH-DATE                 PIC X(8).
           05  FILLER                  PIC X(80).
       01  SCREEN-EXC.
           05  XE-REASON               PIC X(29).
           05  XE-ID                   PIC X(12).
           05  FILLER                  PIC X VALUE SPACE.
           05  XE-DATE                 PIC X(8).
           05  FILLER                  PIC X VALUE SPACE.
           05  XE-TYPE                 PIC X(3).
           05  FILLER                  PIC X VALUE SPACE.
           05  XE-ACCT                 PIC X(10).
           05  FILLER                  PIC X VALUE SPACE.
           05  XE-AMOUNT               PIC X(11).
           05  FILLER                  PIC X VALUE SPACE.
       PROCEDURE DIVISION.
       MAIN-LOGIC.
           OPEN INPUT DATE-IN.
           READ DATE-IN AT END MOVE ZEROS TO DC-DATE.
           MOVE DC-DATE TO WS-BUS-DATE.
           CLOSE DATE-IN.
           OPEN INPUT HIST-IN STMT-IN EXC-IN REC-IN PEND-R
               OUTPUT LINE-OUT.
           MOVE SPACES TO RPT-REC.
           SUBTRACT WS-BUS-DATE FROM 99999999 GIVING RP-NEWEST.
           PERFORM PUBLISH-HISTORY.
           PERFORM PUBLISH-STATEMENTS.
           PERFORM PUBLISH-EXCEPTIONS.
           PERFORM PUBLISH-RECONCILIATION.
           CLOSE HIST-IN STMT-IN EXC-IN REC-IN PEND-R LINE-OUT.
           DISPLAY 'OBPUB ' WS-BUS-DATE ' LINES ' WS-LINES.
           STOP RUN.
       WRITE-LINE.
           WRITE LINE-REC FROM RPT-REC.
           ADD 1 TO WS-LINES.
      *
       PUBLISH-HISTORY.
           MOVE 'H' TO RP-KIND.
           MOVE 'N' TO WS-EOF.
           PERFORM READ-HIST.
           PERFORM HIST-ONE UNTIL WS-EOF = 'Y'.
       READ-HIST.
           READ HIST-IN INTO HIST-REC AT END MOVE 'Y' TO WS-EOF.
       HIST-ONE.
           MOVE HI-ACCT TO RP-ACCT.
           MOVE HI-LEG TO WS-LEG.
           COMPUTE RP-LINE = HI-SEQ * 10 + WS-LEG.
           MOVE HI-DATE TO ML-DATE.
           MOVE HI-TYPE TO ML-TYPE.
           MOVE HI-TRAN-ID TO ML-ID.
           MOVE HI-TEXT TO ML-TEXT.
           MOVE HI-AMOUNT TO ML-AMOUNT.
           MOVE HI-BALANCE TO ML-BALANCE.
           MOVE MOVE-LINE TO RP-TEXT.
           PERFORM WRITE-LINE.
           PERFORM READ-HIST.
      *
      *    A REJECT ALSO BELONGS TO THE HISTORY OF ITS ACCOUNT. NOT A
      *    NUMBER: NOBODY'S ACCOUNT, SO ONLY IN THE EXCEPTION REPORT.
       WRITE-REJECT.
           MOVE EX-SEQ TO WS-SEQ.
           MOVE 'H' TO RP-KIND.
           MOVE TR-ACCT TO RP-ACCT.
           COMPUTE RP-LINE = WS-SEQ * 10 + 9.
           PERFORM FIND-OWNER.
           MOVE WS-BUS-DATE TO ML-DATE.
           MOVE TR-TYPE TO ML-TYPE.
           MOVE TR-ID TO ML-ID.
           MOVE EX-CODE TO RJ-REASON.
           MOVE WS-REJ-TEXT TO ML-TEXT.
           MOVE ZERO TO ML-AMOUNT.
           IF TR-AMOUNT-X NUMERIC MOVE TR-AMOUNT TO ML-AMOUNT.
           MOVE '  NOT VALID' TO ML-WHY.
           IF EX-CODE = 'P01' MOVE '  NO SUCH ACCOUNT' TO ML-WHY.
           IF EX-CODE = 'P02' MOVE '  NOT ACTIVE' TO ML-WHY.
           IF EX-CODE = 'P03' MOVE '  NO FUNDS' TO ML-WHY.
           MOVE MOVE-LINE TO RP-TEXT.
           PERFORM WRITE-LINE.
           MOVE SPACES TO RP-USER.
      *    NOT FOUND, OR WITHOUT AN OWNER: ONLY A SUPERVISOR SEES THE
      *    LINE (THERE IS NO USER '?').
       FIND-OWNER.
           MOVE SPACES TO RP-USER.
           MOVE TR-ID TO WS-KEY.
           READ PEND-R INTO PEND-REC
               INVALID KEY MOVE '?' TO PN-USER OF PEND-REC.
           MOVE PN-USER OF PEND-REC TO RP-USER.
           IF RP-USER = SPACES MOVE '?' TO RP-USER.
      *
      *    THE FILE HOLDS THE LAST STATEMENTS MADE, OF ANY MONTH.
       PUBLISH-STATEMENTS.
           MOVE 'S' TO RP-KIND.
           MOVE ZERO TO WS-NO.
           MOVE SPACES TO RP-ACCT.
           MOVE 'N' TO WS-EOF WS-CURRENT.
           PERFORM READ-STMT.
           IF WS-EOF = 'N' AND ST-MONTH = WS-BUS-MONTH
               MOVE 'Y' TO WS-CURRENT
               MOVE WS-BUS-MONTH TO WP-MONTH.
           PERFORM STMT-ONE UNTIL WS-EOF = 'Y' OR WS-CURRENT = 'N'.
       READ-STMT.
           READ STMT-IN INTO ST-LINE AT END MOVE 'Y' TO WS-EOF.
      *    AFTER THE LAST ACCOUNT: COUNT AND CHECK OF THE WHOLE RUN.
       STMT-ONE.
           IF SA-LABEL = 'STATEMENT ACCOUNT ' MOVE SA-ACCT TO RP-ACCT.
           IF SA-LABEL = 'STATEMENTS        '
               OR SA-LABEL = 'BR-S02 CLOSING = M'
               MOVE SPACES TO RP-ACCT.
           IF RP-ACCT NOT = SPACES
               PERFORM LAY-OUT-STATEMENT
               ADD 1 TO WS-NO
               MOVE WS-NO TO RP-LINE
               MOVE SCREEN-LINE TO RP-TEXT
               PERFORM WRITE-LINE.
           PERFORM READ-STMT.
       LAY-OUT-STATEMENT.
           MOVE SPACES TO SCREEN-LINE.
           IF SM-DATE NUMERIC AND SM-SEQ NUMERIC
               MOVE SM-DATE TO XM-DATE
               MOVE SM-TYPE TO XM-TYPE
               MOVE SM-ID TO XM-ID
               MOVE SM-TEXT TO XM-TEXT
               MOVE SM-AMOUNT TO XM-AMOUNT
               MOVE SM-RUNNING TO XM-RUNNING
           ELSE IF SB-LABEL = 'OPENING BALANCE'
               OR SB-LABEL = 'CLOSING BALANCE'
               MOVE SB-LABEL TO SL-LEFT
               MOVE SB-VALUE TO SL-VALUE
           ELSE
               MOVE ST-LINE TO SCREEN-LINE.
           IF SA-LABEL = 'STATEMENT ACCOUNT '
               MOVE WS-PERIOD TO SL-PERIOD.
      *
       PUBLISH-EXCEPTIONS.
           MOVE ZERO TO WS-NO.
           MOVE 'N' TO WS-EOF WS-CURRENT.
           PERFORM READ-EXC.
           IF WS-EOF = 'N' AND EH-DATE = WS-BUS-DATE
               MOVE 'Y' TO WS-CURRENT.
           IF WS-CURRENT = 'N'
               MOVE 'NO EXCEPTION REPORT WAS KEPT FOR THIS DAY'
                   TO EX-LINE
               PERFORM WRITE-EXC.
           PERFORM EXC-ONE UNTIL WS-EOF = 'Y' OR WS-CURRENT = 'N'.
       READ-EXC.
           READ EXC-IN INTO EX-LINE AT END MOVE 'Y' TO WS-EOF.
       EXC-ONE.
           IF EX-SEQ NUMERIC
               MOVE EX-TRAN TO TRAN-REC
               MOVE EX-REASON TO XE-REASON
               MOVE TR-ID TO XE-ID
               MOVE TR-DATE TO XE-DATE
               MOVE TR-TYPE TO XE-TYPE
               MOVE TR-ACCT TO XE-ACCT
               MOVE TR-AMOUNT-X TO XE-AMOUNT
               IF TR-ACCT NUMERIC PERFORM WRITE-REJECT.
           PERFORM WRITE-EXC.
           PERFORM READ-EXC.
       WRITE-EXC.
           MOVE 'X' TO RP-KIND.
           MOVE '0000000000' TO RP-ACCT.
           ADD 1 TO WS-NO.
           MOVE WS-NO TO RP-LINE.
           MOVE EX-LINE TO RP-TEXT.
           IF EX-SEQ NUMERIC MOVE SCREEN-EXC TO RP-TEXT.
           PERFORM WRITE-LINE.
      *
      *    THE REPORT HAS THE DATE WHERE THE EXCEPTION REPORT HAS IT.
       PUBLISH-RECONCILIATION.
           MOVE 'R' TO RP-KIND.
           MOVE '0000000000' TO RP-ACCT.
           MOVE ZERO TO WS-NO.
           MOVE 'N' TO WS-EOF WS-CURRENT.
           PERFORM READ-REC.
           IF WS-EOF = 'N' AND EH-DATE = WS-BUS-DATE
               MOVE 'Y' TO WS-CURRENT.
           IF WS-CURRENT = 'N'
               MOVE 'NO RECONCILIATION WAS KEPT FOR THIS DAY'
                   TO EX-LINE
               PERFORM WRITE-REC.
           PERFORM REC-ONE UNTIL WS-EOF = 'Y' OR WS-CURRENT = 'N'.
       READ-REC.
           READ REC-IN INTO EX-LINE AT END MOVE 'Y' TO WS-EOF.
       REC-ONE.
           PERFORM WRITE-REC.
           PERFORM READ-REC.
       WRITE-REC.
           ADD 1 TO WS-NO.
           MOVE WS-NO TO RP-LINE.
           MOVE EX-LINE TO RP-TEXT.
           PERFORM WRITE-LINE.
