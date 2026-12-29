       IDENTIFICATION DIVISION.
       PROGRAM-ID. BKSTM.
      * MONTH-END STEP: ACCOUNT STATEMENTS (BR-S01, BR-S02). INPUT: THE
      * MONTH'S HISTORY SORTED BY ACCOUNT, DATE, SEQUENCE AND LEG.
      * MERGES IT WITH ACCTMAST IN KEY ORDER; ONE STATEMENT PER ACCOUNT
      * WITH MOVEMENTS OR A NON-ZERO BALANCE: CUSTOMER, OPENING BALANCE,
      * MOVEMENTS WITH RUNNING BALANCE, CLOSING BALANCE. THEN THE
      * STATEMENT OPENING BALANCE := CLOSING. RC 8 IF A CLOSING BALANCE
      * DIFFERS FROM THE MASTER (BR-S02).
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT DATE-IN  ASSIGN TO UT-S-BKDATE.
           SELECT HIST-IN  ASSIGN TO UT-S-HIST.
           SELECT ACCT-MAST ASSIGN TO DA-I-ACCTMAST
               ACCESS IS SEQUENTIAL
               RECORD KEY IS AC-NO OF ACCT-REC.
           SELECT CUST-MAST ASSIGN TO DA-I-CUSTMAST
               ACCESS IS RANDOM
               NOMINAL KEY IS WS-CUST-KEY
               RECORD KEY IS CU-ID OF CUST-FD-REC.
           SELECT RPT-OUT  ASSIGN TO UT-S-REPORT.
       DATA DIVISION.
       FILE SECTION.
       FD  DATE-IN  LABEL RECORDS ARE OMITTED
           RECORD CONTAINS 80 CHARACTERS.
       01  DATE-CARD.
           05  DC-MONTH                PIC X(6).
           05  FILLER                  PIC X(74).
       FD  HIST-IN  LABEL RECORDS ARE STANDARD
           BLOCK CONTAINS 10 RECORDS
           RECORD CONTAINS 80 CHARACTERS.
       01  HIST-IN-REC                 PIC X(80).
       FD  ACCT-MAST LABEL RECORDS ARE STANDARD
           RECORD CONTAINS 120 CHARACTERS.
       01  ACCT-REC COPY ACCTREC.
       FD  CUST-MAST LABEL RECORDS ARE STANDARD
           RECORD CONTAINS 200 CHARACTERS.
       01  CUST-FD-REC COPY CUSTREC.
       FD  RPT-OUT  LABEL RECORDS ARE OMITTED
           RECORD CONTAINS 120 CHARACTERS.
       01  RPT-LINE                    PIC X(120).
       WORKING-STORAGE SECTION.
       01  WS-ACCT COPY ACCTREC.
       01  WS-CUST COPY CUSTREC.
       01  HIST-REC COPY HISTREC.
       01  WS-CUST-KEY                 PIC X(8).
       01  WS-MONTH                    PIC X(6).
       01  WS-HIST-MONTH               PIC X(6).
       01  WS-ACCT-EOF                 PIC X VALUE 'N'.
       01  WS-HIST-EOF                 PIC X VALUE 'N'.
       01  WS-RUNNING                  PIC S9(11)V99 COMP-3.
       01  WS-STATEMENTS               PIC 9(7) VALUE ZERO.
       01  WS-S02                      PIC X(4) VALUE 'PASS'.
       01  WS-I                        PIC 9.
       01  RPT-HEAD.
           05  FILLER                  PIC X(25)
               VALUE 'BKSTM STATEMENTS  PERIOD '.
           05  RH-MONTH                PIC X(6).
           05  FILLER                  PIC X(89) VALUE SPACES.
       01  RPT-ACCOUNT.
           05  FILLER                  PIC X(18)
               VALUE 'STATEMENT ACCOUNT '.
           05  RS-ACCT                 PIC X(10).
           05  FILLER                  PIC X(10) VALUE ' CUSTOMER '.
           05  RS-CUST                 PIC X(8).
           05  FILLER                  PIC X(74) VALUE SPACES.
       01  RPT-TEXT.
           05  FILLER                  PIC X(4) VALUE SPACES.
           05  RX-TEXT                 PIC X(30).
           05  FILLER                  PIC X(86) VALUE SPACES.
       01  RPT-BALANCE.
           05  RB-LABEL                PIC X(74).
           05  RB-VALUE                PIC -Z,ZZZ,ZZZ,ZZ9.99.
           05  FILLER                  PIC X(29) VALUE SPACES.
       01  RPT-MOVE.
           05  RM-DATE                 PIC X(8).
           05  FILLER                  PIC X VALUE SPACE.
           05  RM-SEQ                  PIC 9(6).
           05  FILLER                  PIC X VALUE SPACE.
           05  RM-TYPE                 PIC X(3).
           05  FILLER                  PIC X VALUE SPACE.
           05  RM-TRAN-ID              PIC X(12).
           05  FILLER                  PIC X VALUE SPACE.
           05  RM-TEXT                 PIC X(24).
           05  FILLER                  PIC X VALUE SPACE.
           05  RM-AMOUNT               PIC -ZZZ,ZZZ,ZZ9.99.
           05  FILLER                  PIC X VALUE SPACE.
           05  RM-RUNNING              PIC -Z,ZZZ,ZZZ,ZZ9.99.
           05  FILLER                  PIC X(29) VALUE SPACES.
       01  RPT-MISMATCH.
           05  FILLER                  PIC X(48)
               VALUE '*** BR-S02 CLOSING BALANCE DIFFERS FROM MASTER  '.
           05  RZ-MASTER               PIC -Z,ZZZ,ZZZ,ZZ9.99.
           05  FILLER                  PIC X(55) VALUE SPACES.
       01  RPT-COUNT.
           05  RC-LABEL                PIC X(20).
           05  RC-VALUE                PIC Z,ZZZ,ZZ9.
           05  FILLER                  PIC X(91) VALUE SPACES.
       01  RPT-CHECK.
           05  FILLER                  PIC X(30)
               VALUE 'BR-S02 CLOSING = MASTER'.
           05  RK-RESULT               PIC X(4).
           05  FILLER                  PIC X(86) VALUE SPACES.
       PROCEDURE DIVISION.
       MAIN-LOGIC.
           OPEN INPUT DATE-IN HIST-IN CUST-MAST I-O ACCT-MAST
               OUTPUT RPT-OUT.
           READ DATE-IN AT END MOVE SPACES TO DC-MONTH.
           MOVE DC-MONTH TO WS-MONTH RH-MONTH.
           WRITE RPT-LINE FROM RPT-HEAD.
           PERFORM READ-HISTORY.
           READ ACCT-MAST INTO WS-ACCT AT END MOVE 'Y' TO WS-ACCT-EOF.
           PERFORM ONE-ACCOUNT UNTIL WS-ACCT-EOF = 'Y'.
           MOVE 'STATEMENTS' TO RC-LABEL.
           MOVE WS-STATEMENTS TO RC-VALUE.
           WRITE RPT-LINE FROM RPT-COUNT.
           MOVE WS-S02 TO RK-RESULT.
           WRITE RPT-LINE FROM RPT-CHECK.
           CLOSE DATE-IN HIST-IN CUST-MAST ACCT-MAST RPT-OUT.
           IF WS-S02 = 'FAIL' MOVE 8 TO RETURN-CODE.
           STOP RUN.
       ONE-ACCOUNT.
      *    HISTORY OF ACCOUNTS NOT IN THE MASTER CANNOT OCCUR (BKPOST
      *    AND BKINT ONLY POST TO EXISTING ACCOUNTS); IT IS SKIPPED.
           PERFORM READ-HISTORY UNTIL WS-HIST-EOF = 'Y'
               OR HI-ACCT NOT < AC-NO OF WS-ACCT.
           MOVE AC-STMT-OPEN OF WS-ACCT TO WS-RUNNING.
           IF (WS-HIST-EOF = 'N' AND HI-ACCT = AC-NO OF WS-ACCT)
               OR AC-BALANCE OF WS-ACCT NOT = ZERO
               PERFORM WRITE-STATEMENT.
           MOVE WS-RUNNING TO AC-STMT-OPEN OF WS-ACCT.
           REWRITE ACCT-REC FROM WS-ACCT.
           READ ACCT-MAST INTO WS-ACCT AT END MOVE 'Y' TO WS-ACCT-EOF.
       WRITE-STATEMENT.
           ADD 1 TO WS-STATEMENTS.
           PERFORM WRITE-CUSTOMER.
           MOVE 'OPENING BALANCE' TO RB-LABEL.
           MOVE WS-RUNNING TO RB-VALUE.
           WRITE RPT-LINE FROM RPT-BALANCE.
           PERFORM WRITE-MOVE UNTIL WS-HIST-EOF = 'Y'
               OR HI-ACCT NOT = AC-NO OF WS-ACCT.
           MOVE 'CLOSING BALANCE' TO RB-LABEL.
           MOVE WS-RUNNING TO RB-VALUE.
           WRITE RPT-LINE FROM RPT-BALANCE.
           IF WS-RUNNING NOT = AC-BALANCE OF WS-ACCT
               MOVE 'FAIL' TO WS-S02
               MOVE AC-BALANCE OF WS-ACCT TO RZ-MASTER
               WRITE RPT-LINE FROM RPT-MISMATCH.
           MOVE SPACES TO RPT-LINE.
           WRITE RPT-LINE.
       WRITE-CUSTOMER.
           MOVE AC-NO OF WS-ACCT TO RS-ACCT.
           MOVE AC-CUST-ID OF WS-ACCT TO RS-CUST WS-CUST-KEY.
           MOVE SPACES TO WS-CUST.
           READ CUST-MAST INTO WS-CUST
               INVALID KEY MOVE '*** CUSTOMER NOT FOUND' TO CU-NAME
                   OF WS-CUST.
           WRITE RPT-LINE FROM RPT-ACCOUNT.
           MOVE CU-NAME OF WS-CUST TO RX-TEXT.
           WRITE RPT-LINE FROM RPT-TEXT.
           MOVE 1 TO WS-I.
           PERFORM WRITE-ADDRESS UNTIL WS-I > 3.
       WRITE-ADDRESS.
           MOVE CU-ADDR OF WS-CUST (WS-I) TO RX-TEXT.
           WRITE RPT-LINE FROM RPT-TEXT.
           ADD 1 TO WS-I.
       WRITE-MOVE.
           ADD HI-AMOUNT TO WS-RUNNING.
           MOVE HI-DATE TO RM-DATE.
           MOVE HI-SEQ TO RM-SEQ.
           MOVE HI-TYPE TO RM-TYPE.
           MOVE HI-TRAN-ID TO RM-TRAN-ID.
           MOVE HI-TEXT TO RM-TEXT.
           MOVE HI-AMOUNT TO RM-AMOUNT.
           MOVE WS-RUNNING TO RM-RUNNING.
           WRITE RPT-LINE FROM RPT-MOVE.
           PERFORM READ-HISTORY.
       READ-HISTORY.
      *    NEXT HISTORY RECORD OF THE STATEMENT MONTH (OLDER MONTHS IN
      *    THE GENERATIONS ARE SKIPPED).
           READ HIST-IN INTO HIST-REC AT END MOVE 'Y' TO WS-HIST-EOF.
           MOVE HI-DATE TO WS-HIST-MONTH.
           IF WS-HIST-EOF = 'N' AND WS-HIST-MONTH NOT = WS-MONTH
               GO TO READ-HISTORY.
