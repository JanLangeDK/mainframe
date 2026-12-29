       IDENTIFICATION DIVISION.
       PROGRAM-ID. BKHLIST.
      * READ-ONLY: LIST A HISTORY DATASET, ONE LINE PER RECORD, AT FULL
      * PRECISION (TEST EVIDENCE, STATEMENT CROSS-CHECKS).
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT HIST-IN  ASSIGN TO UT-S-HIST.
           SELECT LIST-OUT ASSIGN TO UT-S-LISTOUT.
       DATA DIVISION.
       FILE SECTION.
       FD  HIST-IN  LABEL RECORDS ARE STANDARD
           BLOCK CONTAINS 10 RECORDS
           RECORD CONTAINS 80 CHARACTERS.
       01  HIST-IN-REC                 PIC X(80).
       FD  LIST-OUT LABEL RECORDS ARE OMITTED
           RECORD CONTAINS 100 CHARACTERS.
       01  LIST-REC                    PIC X(100).
       WORKING-STORAGE SECTION.
       01  HIST-REC COPY HISTREC.
       01  WS-EOF                      PIC X VALUE 'N'.
       01  LIST-LINE.
           05  HL-DATE                 PIC X(8).
           05  FILLER                  PIC X VALUE SPACE.
           05  HL-SEQ                  PIC 9(6).
           05  FILLER                  PIC X VALUE SPACE.
           05  HL-LEG                  PIC X.
           05  FILLER                  PIC X VALUE SPACE.
           05  HL-ACCT                 PIC X(10).
           05  FILLER                  PIC X VALUE SPACE.
           05  HL-TYPE                 PIC X(3).
           05  FILLER                  PIC X VALUE SPACE.
           05  HL-AMOUNT               PIC +9(9).99.
           05  FILLER                  PIC X VALUE SPACE.
           05  HL-BALANCE              PIC +9(11).99.
           05  FILLER                  PIC X VALUE SPACE.
           05  HL-TRAN-ID              PIC X(12).
           05  FILLER                  PIC X VALUE SPACE.
           05  HL-TEXT                 PIC X(24).
       PROCEDURE DIVISION.
       MAIN-LOGIC.
           OPEN INPUT HIST-IN OUTPUT LIST-OUT.
           READ HIST-IN INTO HIST-REC AT END MOVE 'Y' TO WS-EOF.
           PERFORM LIST-ONE UNTIL WS-EOF = 'Y'.
           CLOSE HIST-IN LIST-OUT.
           STOP RUN.
       LIST-ONE.
           MOVE HI-DATE TO HL-DATE.
           MOVE HI-SEQ TO HL-SEQ.
           MOVE HI-LEG TO HL-LEG.
           MOVE HI-ACCT TO HL-ACCT.
           MOVE HI-TYPE TO HL-TYPE.
           MOVE HI-AMOUNT TO HL-AMOUNT.
           MOVE HI-BALANCE TO HL-BALANCE.
           MOVE HI-TRAN-ID TO HL-TRAN-ID.
           MOVE HI-TEXT TO HL-TEXT.
           WRITE LIST-REC FROM LIST-LINE.
           READ HIST-IN INTO HIST-REC AT END MOVE 'Y' TO WS-EOF.
