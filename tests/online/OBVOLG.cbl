       IDENTIFICATION DIVISION.
       PROGRAM-ID. OBVOLG.
      * TEST ONLY: MANY PENDING REQUESTS (IDS FROM ON5000000001) TO
      * MEASURE THE ACCOUNT INQUIRY. PARMIN: 1-7 COUNT,
      * 8 STATUS (BLANK: P), 9-16 BUSINESS DATE, 17-19 TYPE
      * (BLANK: XFR, OLD: NONE, AS RECORDED BEFORE PLAN 13).
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT PARM-IN  ASSIGN TO UT-S-PARMIN.
           SELECT REC-OUT  ASSIGN TO UT-S-RECOUT.
       DATA DIVISION.
       FILE SECTION.
       FD  PARM-IN  LABEL RECORDS ARE OMITTED
           RECORD CONTAINS 80 CHARACTERS.
       01  PARM-CARD.
           05  PC-COUNT                PIC 9(7).
           05  PC-STATUS               PIC X.
           05  PC-BUS-DATE             PIC X(8).
           05  PC-TYPE                 PIC X(3).
           05  FILLER                  PIC X(61).
       FD  REC-OUT  LABEL RECORDS ARE STANDARD
           BLOCK CONTAINS 10 RECORDS
           RECORD CONTAINS 120 CHARACTERS.
       01  OUT-REC                     PIC X(120).
       WORKING-STORAGE SECTION.
       01  PEND-REC COPY PENDREC.
       01  WS-COUNT                    PIC 9(7).
       01  WS-STATUS                   PIC X.
       01  WS-BUS-DATE                 PIC X(8).
       01  WS-TYPE                     PIC X(3).
       01  WS-I                        PIC 9(7) VALUE ZERO.
       01  WS-ID.
           05  FILLER                  PIC X(5) VALUE 'ON500'.
           05  WS-ID-NO                PIC 9(7).
       PROCEDURE DIVISION.
       MAIN-LOGIC.
           OPEN INPUT PARM-IN OUTPUT REC-OUT.
           READ PARM-IN AT END MOVE ZERO TO PC-COUNT.
           MOVE PC-COUNT TO WS-COUNT.
           MOVE PC-STATUS TO WS-STATUS.
           MOVE PC-BUS-DATE TO WS-BUS-DATE.
           IF WS-STATUS = SPACE MOVE 'P' TO WS-STATUS.
           MOVE PC-TYPE TO WS-TYPE.
           IF WS-TYPE = SPACES MOVE 'XFR' TO WS-TYPE.
           IF WS-TYPE = 'OLD' MOVE SPACES TO WS-TYPE.
           PERFORM WRITE-ONE UNTIL WS-I NOT < WS-COUNT.
           CLOSE PARM-IN REC-OUT.
           STOP RUN.
       WRITE-ONE.
           ADD 1 TO WS-I.
           MOVE WS-I TO WS-ID-NO.
           MOVE SPACES TO PEND-REC.
           MOVE WS-ID TO PN-ID.
           MOVE WS-STATUS TO PN-STATUS.
           MOVE WS-TYPE TO PN-TYPE.
           MOVE WS-BUS-DATE TO PN-BUS-DATE.
           MOVE '0000001002' TO PN-ACCT.
           MOVE '0000001001' TO PN-TO-ACCT.
           MOVE 1.00 TO PN-AMOUNT.
           MOVE ZERO TO PN-LAST-NO.
           WRITE OUT-REC FROM PEND-REC.
