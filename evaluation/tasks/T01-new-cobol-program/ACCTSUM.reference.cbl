       IDENTIFICATION DIVISION.
       PROGRAM-ID. ACCTSUM.
      * REFERENCE SOLUTION OF EVALUATION TASK T01 (NOT GIVEN TO AGENTS).
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT ACCT-FILE ASSIGN TO UT-S-ACCTIN.
           SELECT RPT-FILE ASSIGN TO UT-S-RPTOUT.
       DATA DIVISION.
       FILE SECTION.
       FD  ACCT-FILE
           LABEL RECORDS ARE OMITTED
           RECORD CONTAINS 80 CHARACTERS.
       01  ACCT-REC COPY ACCTLOAD.
       FD  RPT-FILE
           LABEL RECORDS ARE OMITTED
           RECORD CONTAINS 80 CHARACTERS.
       01  RPT-REC                     PIC X(80).
       WORKING-STORAGE SECTION.
       01  WS-EOF                      PIC X VALUE 'N'.
       01  WS-AMOUNT                   PIC S9(11)V99 COMP-3.
       01  WS-TOTALS.
           05  WS-ROW OCCURS 3 TIMES.
               10  WS-COUNT            PIC S9(7) COMP-3.
               10  WS-SUM              PIC S9(11)V99 COMP-3.
       01  WS-I                        PIC 9.
       01  WS-LINE.
           05  WL-TYPE                 PIC X(6).
           05  WL-COUNT                PIC ZZZZZZZ9.
           05  FILLER                  PIC XX VALUE SPACES.
           05  WL-SUM                  PIC ZZZ,ZZZ,ZZ9.99-.
           05  FILLER                  PIC X(49) VALUE SPACES.
       PROCEDURE DIVISION.
       MAIN-LOGIC.
           MOVE ZERO TO WS-COUNT (1) WS-COUNT (2) WS-COUNT (3)
               WS-SUM (1) WS-SUM (2) WS-SUM (3).
           OPEN INPUT ACCT-FILE OUTPUT RPT-FILE.
           MOVE 'ACCOUNT SUMMARY BY TYPE' TO RPT-REC.
           WRITE RPT-REC.
           MOVE 'TYPE  ACCOUNTS          BALANCE' TO RPT-REC.
           WRITE RPT-REC.
           READ ACCT-FILE AT END MOVE 'Y' TO WS-EOF.
           PERFORM ADD-ONE UNTIL WS-EOF = 'Y'.
           MOVE 'C' TO WL-TYPE.
           MOVE 1 TO WS-I.
           PERFORM PRINT-ROW.
           MOVE 'S' TO WL-TYPE.
           MOVE 2 TO WS-I.
           PERFORM PRINT-ROW.
           MOVE 'TOTAL' TO WL-TYPE.
           MOVE 3 TO WS-I.
           PERFORM PRINT-ROW.
           CLOSE ACCT-FILE RPT-FILE.
           STOP RUN.
       ADD-ONE.
           MOVE AL-BALANCE TO WS-AMOUNT.
           IF AL-BAL-SIGN = '-' COMPUTE WS-AMOUNT = ZERO - WS-AMOUNT.
           IF AL-TYPE = 'C' ADD 1 TO WS-COUNT (1)
               ADD WS-AMOUNT TO WS-SUM (1).
           IF AL-TYPE = 'S' ADD 1 TO WS-COUNT (2)
               ADD WS-AMOUNT TO WS-SUM (2).
           ADD 1 TO WS-COUNT (3).
           ADD WS-AMOUNT TO WS-SUM (3).
           READ ACCT-FILE AT END MOVE 'Y' TO WS-EOF.
       PRINT-ROW.
           MOVE WS-COUNT (WS-I) TO WL-COUNT.
           MOVE WS-SUM (WS-I) TO WL-SUM.
           MOVE WS-LINE TO RPT-REC.
           WRITE RPT-REC.
