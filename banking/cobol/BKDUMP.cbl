       IDENTIFICATION DIVISION.
       PROGRAM-ID. BKDUMP.
      * DUMP BOTH MASTERS IN KEY ORDER AS FIXED-FORMAT TEXT LINES:
      * THE COMPARABLE STATE OF THE BANK FOR TESTS AND RECONCILIATION.
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT ACCT-MAST ASSIGN TO DA-I-ACCTMAST
               ACCESS IS SEQUENTIAL
               RECORD KEY IS AC-NO.
           SELECT CUST-MAST ASSIGN TO DA-I-CUSTMAST
               ACCESS IS SEQUENTIAL
               RECORD KEY IS CU-ID.
           SELECT REPORT-OUT ASSIGN TO UT-S-DUMPOUT.
       DATA DIVISION.
       FILE SECTION.
       FD  ACCT-MAST LABEL RECORDS ARE STANDARD
           RECORD CONTAINS 120 CHARACTERS.
       01  ACCT-REC COPY ACCTREC.
       FD  CUST-MAST LABEL RECORDS ARE STANDARD
           RECORD CONTAINS 200 CHARACTERS.
       01  CUST-REC COPY CUSTREC.
       FD  REPORT-OUT LABEL RECORDS ARE OMITTED
           RECORD CONTAINS 120 CHARACTERS.
       01  REPORT-LINE                 PIC X(120).
       WORKING-STORAGE SECTION.
       01  WS-EOF                      PIC X VALUE 'N'.
       01  WS-I                        PIC 9.
       01  ACCT-LINE.
      *    LINE 1: IDENTITY, BALANCE, LIMIT, RATES, DATES
           05  DL-NO                   PIC X(10).
           05  FILLER                  PIC X VALUE SPACE.
           05  DL-CUST                 PIC X(8).
           05  FILLER                  PIC X VALUE SPACE.
           05  DL-TYPE                 PIC X.
           05  DL-STATUS               PIC X.
           05  FILLER                  PIC X VALUE SPACE.
           05  DL-BALANCE              PIC +9(11).99.
           05  FILLER                  PIC X VALUE SPACE.
           05  DL-OD-LIMIT             PIC 9(7).99.
           05  FILLER                  PIC X VALUE SPACE.
           05  DL-CR-RATE              PIC .9(5).
           05  FILLER                  PIC X VALUE SPACE.
           05  DL-OD-RATE              PIC .9(5).
           05  FILLER                  PIC X VALUE SPACE.
           05  DL-LAST-ACT             PIC X(8).
           05  FILLER                  PIC X VALUE SPACE.
           05  DL-FEE-DATE             PIC X(8).
           05  FILLER                  PIC X(39) VALUE SPACES.
       01  ACCR-LINE.
      *    LINE 2: ACCRUALS AND STATEMENT OPENING BALANCE
           05  DR-NO                   PIC X(10).
           05  FILLER                  PIC X(4) VALUE ' ACR'.
           05  FILLER                  PIC X VALUE SPACE.
           05  DR-ACC-CR               PIC +9(9).9(6).
           05  FILLER                  PIC X VALUE SPACE.
           05  DR-ACC-DR               PIC +9(9).9(6).
           05  FILLER                  PIC X VALUE SPACE.
           05  DR-STMT-OPEN            PIC +9(11).99.
           05  FILLER                  PIC X(54) VALUE SPACES.
       01  CUST-LINE.
           05  DC-ID                   PIC X(8).
           05  FILLER                  PIC X VALUE SPACE.
           05  DC-STATUS               PIC X.
           05  FILLER                  PIC X VALUE SPACE.
           05  DC-TEXT                 PIC X(30).
           05  FILLER                  PIC X(79) VALUE SPACES.
       PROCEDURE DIVISION.
       MAIN-LOGIC.
           OPEN INPUT ACCT-MAST CUST-MAST OUTPUT REPORT-OUT.
           READ ACCT-MAST AT END MOVE 'Y' TO WS-EOF.
           PERFORM DUMP-ACCOUNT UNTIL WS-EOF = 'Y'.
           MOVE 'N' TO WS-EOF.
           READ CUST-MAST AT END MOVE 'Y' TO WS-EOF.
           PERFORM DUMP-CUSTOMER UNTIL WS-EOF = 'Y'.
           CLOSE ACCT-MAST CUST-MAST REPORT-OUT.
           STOP RUN.
       DUMP-ACCOUNT.
           MOVE AC-NO TO DL-NO.
           MOVE AC-CUST-ID TO DL-CUST.
           MOVE AC-TYPE TO DL-TYPE.
           MOVE AC-STATUS TO DL-STATUS.
           MOVE AC-BALANCE TO DL-BALANCE.
           MOVE AC-OD-LIMIT TO DL-OD-LIMIT.
           MOVE AC-CR-RATE TO DL-CR-RATE.
           MOVE AC-OD-RATE TO DL-OD-RATE.
           MOVE AC-LAST-ACT TO DL-LAST-ACT.
           MOVE AC-FEE-DATE TO DL-FEE-DATE.
           WRITE REPORT-LINE FROM ACCT-LINE.
           MOVE AC-NO TO DR-NO.
           MOVE AC-ACC-CR TO DR-ACC-CR.
           MOVE AC-ACC-DR TO DR-ACC-DR.
           MOVE AC-STMT-OPEN TO DR-STMT-OPEN.
           WRITE REPORT-LINE FROM ACCR-LINE.
           READ ACCT-MAST AT END MOVE 'Y' TO WS-EOF.
       DUMP-CUSTOMER.
           MOVE CU-ID TO DC-ID.
           MOVE CU-STATUS TO DC-STATUS.
           MOVE CU-NAME TO DC-TEXT.
           WRITE REPORT-LINE FROM CUST-LINE.
           MOVE SPACE TO DC-STATUS.
           MOVE 1 TO WS-I.
           PERFORM DUMP-ADDRESS 3 TIMES.
           READ CUST-MAST AT END MOVE 'Y' TO WS-EOF.
       DUMP-ADDRESS.
           MOVE CU-ADDR (WS-I) TO DC-TEXT.
           WRITE REPORT-LINE FROM CUST-LINE.
           ADD 1 TO WS-I.
