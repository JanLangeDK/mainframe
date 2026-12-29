       IDENTIFICATION DIVISION.
       PROGRAM-ID. BKEXC.
      * DAILY STEP 7: EXCEPTION REPORT (BR-E01). INPUT: THE DAY'S
      * VALIDATION AND POSTING REJECTS, SORTED BY REASON, TRANSACTION ID
      * AND SEQUENCE. ONE LINE PER REJECT WITH THE ORIGINAL INPUT
      * RECORD, A TOTAL PER REASON AND A GRAND TOTAL.
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT DATE-IN  ASSIGN TO UT-S-BKDATE.
           SELECT REJ-IN   ASSIGN TO UT-S-REJECTS.
           SELECT RPT-OUT  ASSIGN TO UT-S-REPORT.
       DATA DIVISION.
       FILE SECTION.
       FD  DATE-IN  LABEL RECORDS ARE OMITTED
           RECORD CONTAINS 80 CHARACTERS.
       01  DATE-CARD.
           05  DC-DATE                 PIC X(8).
           05  FILLER                  PIC X(72).
       FD  REJ-IN   LABEL RECORDS ARE STANDARD
           BLOCK CONTAINS 10 RECORDS
           RECORD CONTAINS 90 CHARACTERS.
       01  REJ-IN-REC                  PIC X(90).
       FD  RPT-OUT  LABEL RECORDS ARE OMITTED
           RECORD CONTAINS 120 CHARACTERS.
       01  RPT-LINE                    PIC X(120).
       WORKING-STORAGE SECTION.
       01  WORK-TRAN COPY WORKTRN.
       01  WS-EOF                      PIC X VALUE 'N'.
       01  WS-PREV                     PIC X(3) VALUE SPACES.
       01  WS-GROUP                    PIC 9(7) VALUE ZERO.
       01  WS-TOTAL                    PIC 9(7) VALUE ZERO.
       01  RPT-HEAD.
           05  FILLER                  PIC X(32)
               VALUE 'BKEXC EXCEPTIONS  BUSINESS DATE '.
           05  RH-DATE                 PIC X(8).
           05  FILLER                  PIC X(80) VALUE SPACES.
       01  RPT-DETAIL.
           05  RD-REASON               PIC X(3).
           05  FILLER                  PIC X VALUE SPACE.
           05  RD-TEXT                 PIC X(25).
           05  FILLER                  PIC X VALUE SPACE.
           05  RD-SEQ                  PIC 9(6).
           05  FILLER                  PIC X VALUE SPACE.
           05  RD-RECORD               PIC X(80).
           05  FILLER                  PIC X(3) VALUE SPACES.
       01  RPT-GROUP.
           05  FILLER                  PIC X(6) VALUE 'TOTAL '.
           05  RG-REASON               PIC X(3).
           05  FILLER                  PIC X VALUE SPACE.
           05  RG-TEXT                 PIC X(25).
           05  RG-COUNT                PIC Z,ZZZ,ZZ9.
           05  FILLER                  PIC X(76) VALUE SPACES.
       01  RPT-TOTAL.
           05  FILLER                  PIC X(35)
               VALUE 'TOTAL EXCEPTIONS'.
           05  RT-COUNT                PIC Z,ZZZ,ZZ9.
           05  FILLER                  PIC X(76) VALUE SPACES.
       PROCEDURE DIVISION.
       MAIN-LOGIC.
           OPEN INPUT DATE-IN REJ-IN OUTPUT RPT-OUT.
           READ DATE-IN AT END MOVE SPACES TO DC-DATE.
           MOVE DC-DATE TO RH-DATE.
           WRITE RPT-LINE FROM RPT-HEAD.
           READ REJ-IN INTO WORK-TRAN AT END MOVE 'Y' TO WS-EOF.
           PERFORM LIST-ONE UNTIL WS-EOF = 'Y'.
           IF WS-PREV NOT = SPACES PERFORM WRITE-GROUP.
           MOVE WS-TOTAL TO RT-COUNT.
           WRITE RPT-LINE FROM RPT-TOTAL.
           CLOSE DATE-IN REJ-IN RPT-OUT.
           STOP RUN.
       LIST-ONE.
           IF WT-REASON NOT = WS-PREV AND WS-PREV NOT = SPACES
               PERFORM WRITE-GROUP.
           MOVE WT-REASON TO WS-PREV.
           MOVE WT-REASON TO RD-REASON.
           CALL 'BKETEXT' USING WT-REASON RD-TEXT.
           MOVE WT-SEQ TO RD-SEQ.
           MOVE WT-TRAN TO RD-RECORD.
           WRITE RPT-LINE FROM RPT-DETAIL.
           ADD 1 TO WS-GROUP WS-TOTAL.
           READ REJ-IN INTO WORK-TRAN AT END MOVE 'Y' TO WS-EOF.
       WRITE-GROUP.
           MOVE WS-PREV TO RG-REASON.
           CALL 'BKETEXT' USING WS-PREV RG-TEXT.
           MOVE WS-GROUP TO RG-COUNT.
           WRITE RPT-LINE FROM RPT-GROUP.
           MOVE ZERO TO WS-GROUP.
