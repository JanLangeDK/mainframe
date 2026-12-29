       IDENTIFICATION DIVISION.
       PROGRAM-ID. BKVAL.
      * VALIDATION STEP 5 (INPUT IN SEQUENCE ORDER): APPLY BR-V01..V07
      * (BKVRULE) THEN BR-V08, SPLIT VALID / REJECTED, WRITE CONTROL
      * TOTALS AND A SUMMARY. REFUSES A DATE ALREADY PROCESSED (BR-O02):
      * RC 16 FOR AN INVALID OR ALREADY PROCESSED BUSINESS DATE.
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT DATE-IN  ASSIGN TO UT-S-BKDATE.
           SELECT SYSCTL-F ASSIGN TO UT-S-SYSCTL.
           SELECT WORK-IN  ASSIGN TO UT-S-WORKIN.
           SELECT VALID-OUT ASSIGN TO UT-S-VALID.
           SELECT REJ-OUT  ASSIGN TO UT-S-VALREJ.
           SELECT CTL-OUT  ASSIGN TO UT-S-CTL.
           SELECT RPT-OUT  ASSIGN TO UT-S-REPORT.
       DATA DIVISION.
       FILE SECTION.
       FD  DATE-IN  LABEL RECORDS ARE OMITTED
           RECORD CONTAINS 80 CHARACTERS.
       01  DATE-CARD.
           05  DC-DATE                 PIC X(8).
           05  FILLER                  PIC X(72).
       FD  SYSCTL-F LABEL RECORDS ARE STANDARD
           BLOCK CONTAINS 10 RECORDS
           RECORD CONTAINS 80 CHARACTERS.
       01  SYSCTL-REC                  PIC X(80).
       FD  WORK-IN  LABEL RECORDS ARE STANDARD
           BLOCK CONTAINS 10 RECORDS
           RECORD CONTAINS 90 CHARACTERS.
       01  WORK-IN-REC                 PIC X(90).
       FD  VALID-OUT LABEL RECORDS ARE STANDARD
           BLOCK CONTAINS 10 RECORDS
           RECORD CONTAINS 90 CHARACTERS.
       01  VALID-REC                   PIC X(90).
       FD  REJ-OUT  LABEL RECORDS ARE STANDARD
           BLOCK CONTAINS 10 RECORDS
           RECORD CONTAINS 90 CHARACTERS.
       01  REJ-REC                     PIC X(90).
       FD  CTL-OUT  LABEL RECORDS ARE STANDARD
           BLOCK CONTAINS 10 RECORDS
           RECORD CONTAINS 80 CHARACTERS.
       01  CTL-OUT-REC                 PIC X(80).
       FD  RPT-OUT  LABEL RECORDS ARE OMITTED
           RECORD CONTAINS 80 CHARACTERS.
       01  RPT-LINE                    PIC X(80).
       WORKING-STORAGE SECTION.
       01  WORK-TRAN COPY WORKTRN.
       01  TRAN-REC COPY TRANREC.
       01  CTL-REC COPY CTLREC.
       01  WS-BUS-DATE                 PIC X(8).
       01  WS-VALID-DATE               PIC X.
       01  WS-MONTH-END                PIC X.
       01  SYS-CTL COPY SYSCTL.
       01  WS-OK                       PIC X.
       01  WS-REASON                   PIC X(44).
       01  WS-FUNCTION                 PIC X(8) VALUE 'VALIDATE'.
       01  WS-EOF                      PIC X VALUE 'N'.
       01  WS-READ                     PIC 9(7) VALUE ZERO.
       01  WS-VALID                    PIC 9(7) VALUE ZERO.
       01  WS-REJECTED                 PIC 9(7) VALUE ZERO.
       01  WS-AMOUNT                   PIC S9(13)V99 COMP-3 VALUE ZERO.
       01  RPT-REFUSED.
           05  FILLER                  PIC X(15)
               VALUE 'BKVAL REFUSED: '.
           05  RF-REASON               PIC X(44).
           05  FILLER                  PIC X(21) VALUE SPACES.
       01  RPT-REFUSED-DATES.
           05  FILLER                  PIC X(5) VALUE 'DATE '.
           05  RF-DATE                 PIC X(8).
           05  FILLER                  PIC X(16)
               VALUE ' LAST COMPLETED '.
           05  RF-LAST                 PIC X(8).
           05  FILLER                  PIC X(13) VALUE ' IN PROGRESS '.
           05  RF-OPEN                 PIC X(8).
           05  FILLER                  PIC X(22) VALUE SPACES.
       01  RPT-HEAD.
           05  FILLER                  PIC X(32)
               VALUE 'BKVAL VALIDATION  BUSINESS DATE '.
           05  RH-DATE                 PIC X(8).
           05  FILLER                  PIC X(40) VALUE SPACES.
       01  RPT-COUNT.
           05  RC-LABEL                PIC X(20).
           05  RC-VALUE                PIC Z,ZZZ,ZZ9.
           05  FILLER                  PIC X(51) VALUE SPACES.
       01  RPT-AMOUNT.
           05  RA-LABEL                PIC X(20).
           05  RA-VALUE                PIC -Z,ZZZ,ZZZ,ZZZ,ZZ9.99.
           05  FILLER                  PIC X(39) VALUE SPACES.
       PROCEDURE DIVISION.
       MAIN-LOGIC.
           OPEN INPUT DATE-IN SYSCTL-F.
           READ DATE-IN AT END MOVE SPACES TO DC-DATE.
           MOVE DC-DATE TO WS-BUS-DATE.
           READ SYSCTL-F INTO SYS-CTL AT END MOVE SPACES TO SYS-CTL.
           CLOSE DATE-IN SYSCTL-F.
           CALL 'BKDATE' USING WS-BUS-DATE WS-VALID-DATE WS-MONTH-END.
           OPEN OUTPUT RPT-OUT.
           IF WS-VALID-DATE NOT = 'Y'
               MOVE 'INVALID BUSINESS DATE' TO RF-REASON
               PERFORM REFUSE.
           CALL 'BKORULE' USING WS-FUNCTION WS-BUS-DATE SYS-CTL WS-OK
               WS-REASON.
           IF WS-OK NOT = 'Y'
               MOVE WS-REASON TO RF-REASON
               PERFORM REFUSE.
           OPEN INPUT WORK-IN OUTPUT VALID-OUT REJ-OUT CTL-OUT.
           READ WORK-IN INTO WORK-TRAN AT END MOVE 'Y' TO WS-EOF.
           PERFORM VALIDATE-ONE UNTIL WS-EOF = 'Y'.
           PERFORM WRITE-CONTROL.
           PERFORM WRITE-SUMMARY.
           CLOSE WORK-IN VALID-OUT REJ-OUT CTL-OUT RPT-OUT.
           STOP RUN.
       REFUSE.
      *    BR-O02 / INVALID DATE: REPORT THE REASON, RC 16, NO OUTPUT.
           MOVE WS-BUS-DATE TO RF-DATE.
           MOVE SC-LAST-DATE TO RF-LAST.
           MOVE SC-OPEN-DATE TO RF-OPEN.
           WRITE RPT-LINE FROM RPT-REFUSED.
           WRITE RPT-LINE FROM RPT-REFUSED-DATES.
           CLOSE RPT-OUT.
           MOVE 16 TO RETURN-CODE.
           STOP RUN.
       VALIDATE-ONE.
           ADD 1 TO WS-READ.
           MOVE WT-TRAN TO TRAN-REC.
           CALL 'BKVRULE' USING TRAN-REC WS-BUS-DATE WT-REASON.
           IF WT-REASON = SPACES AND WT-IS-DUP
               MOVE 'V08' TO WT-REASON.
           IF WT-REASON = SPACES
               ADD 1 TO WS-VALID
               ADD TR-AMOUNT TO WS-AMOUNT
               WRITE VALID-REC FROM WORK-TRAN
           ELSE
               ADD 1 TO WS-REJECTED
               WRITE REJ-REC FROM WORK-TRAN.
           READ WORK-IN INTO WORK-TRAN AT END MOVE 'Y' TO WS-EOF.
       WRITE-CONTROL.
           MOVE SPACES TO CTL-REC.
           MOVE 'BKVAL' TO CT-JOB.
           MOVE WS-BUS-DATE TO CT-DATE.
           MOVE WS-READ TO CT-COUNT (1).
           MOVE WS-VALID TO CT-COUNT (2).
           MOVE WS-REJECTED TO CT-COUNT (3).
           MOVE ZERO TO CT-COUNT (4).
           MOVE WS-AMOUNT TO CT-AMOUNT (1).
           MOVE ZERO TO CT-AMOUNT (2).
           WRITE CTL-OUT-REC FROM CTL-REC.
       WRITE-SUMMARY.
           MOVE WS-BUS-DATE TO RH-DATE.
           WRITE RPT-LINE FROM RPT-HEAD.
           MOVE 'RECORDS READ' TO RC-LABEL.
           MOVE WS-READ TO RC-VALUE.
           WRITE RPT-LINE FROM RPT-COUNT.
           MOVE 'VALID' TO RC-LABEL.
           MOVE WS-VALID TO RC-VALUE.
           WRITE RPT-LINE FROM RPT-COUNT.
           MOVE 'REJECTED' TO RC-LABEL.
           MOVE WS-REJECTED TO RC-VALUE.
           WRITE RPT-LINE FROM RPT-COUNT.
           MOVE 'VALID AMOUNT' TO RA-LABEL.
           MOVE WS-AMOUNT TO RA-VALUE.
           WRITE RPT-LINE FROM RPT-AMOUNT.
