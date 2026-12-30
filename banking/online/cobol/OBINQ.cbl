       IDENTIFICATION DIVISION.
       PROGRAM-ID. OBINQ.
      * ONLINE BANKING PILOT: ACCOUNT INQUIRY (TRANSACTION OBIN).
      * READ-ONLY. SHOWS THE POSTED BALANCE (ACCTONL, THE COPY MADE
      * AFTER THE LAST COMPLETED BATCH DAY) AND, SEPARATELY, TRANSFER
      * REQUESTS THAT ARE NOT YET POSTED (PENDING, STATUS P OR E).
       ENVIRONMENT DIVISION.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  OB-COMM COPY OBCOMM.
       01  ACCT-REC COPY ACCTREC.
       01  PEND-REC COPY PENDREC.
       01  AUTH-COMM COPY AUTHCOM.
       01  WS-USER                     PIC X(8).
       01  WS-RESP                     PIC S9(4) COMP.
       01  WS-ACCT                     PIC X(10).
       01  WS-KEY                      PIC X(12).
       01  WS-VIEW-DATE                PIC X(8).
       01  WS-AS-OF.
           05  FILLER                  PIC X(28)
               VALUE 'BALANCES AFTER BUSINESS DAY '.
           05  WA-DATE                 PIC X(8).
       01  WS-EOF                      PIC X.
      *    MORE THAN THIS: NO TOTALS, THE OPERATOR MUST RUN OBARCH.
       01  WS-MAX-READS                PIC S9(8) COMP VALUE +20000.
       01  WS-READS                    PIC S9(8) COMP.
       01  WS-TOO-MANY.
           05  FILLER                  PIC X(47)
               VALUE 'TOO MANY REQUESTS, NO TOTALS. ASK THE OPERATOR.'.
           05  FILLER                  PIC X(15)
               VALUE ' BALANCE AFTER '.
           05  WT-DATE                 PIC X(8).
       01  WS-OUT-TOTAL                PIC S9(11)V99 COMP-3.
       01  WS-IN-TOTAL                 PIC S9(11)V99 COMP-3.
       01  WS-OUT-COUNT                PIC S9(5) COMP-3.
       01  WS-IN-COUNT                 PIC S9(5) COMP-3.
       01  WS-MONEY                    PIC ZZ,ZZZ,ZZZ,ZZ9.99-.
       01  WS-COUNT                    PIC ZZZZ9.
      *    THE FIVE LATEST REQUESTS OF THE ACCOUNT, OLDEST FIRST.
       01  WS-LINES.
           05  WS-LINE                 PIC X(76) OCCURS 5 TIMES.
       01  WS-NEW-LINE.
           05  NL-ID                   PIC X(12).
           05  FILLER                  PIC X(2) VALUE SPACES.
           05  NL-FROM                 PIC X(10).
           05  FILLER                  PIC X(2) VALUE SPACES.
           05  NL-TO                   PIC X(10).
           05  FILLER                  PIC X(1) VALUE SPACE.
           05  NL-AMOUNT               PIC ZZZ,ZZZ,ZZ9.99.
           05  FILLER                  PIC X(2) VALUE SPACES.
           05  NL-STATUS               PIC X(8).
           05  FILLER                  PIC X(1) VALUE SPACE.
           05  NL-REASON               PIC X(3).
           05  FILLER                  PIC X(11) VALUE SPACES.
       COPY OBSINQ.
       COPY KIKAID.
       LINKAGE SECTION.
       01  KIKCOMMAREA                 PIC X(80).
       PROCEDURE DIVISION.
       MAIN-LOGIC.
           MOVE SPACES TO OB-COMM.
           MOVE 'N' TO CA-MODE.
           IF EIBCALEN > ZERO MOVE KIKCOMMAREA TO OB-COMM.
           IF EIBCALEN > ZERO AND CA-MODE NOT = 'N'
               AND EIBAID = KIKPF3
               PERFORM GO-MENU.
           IF CA-MODE = 'A'
               PERFORM SHOW-CHOSEN
           ELSE IF CA-MODE = 'N' OR EIBAID = KIKCLEAR
               MOVE LOW-VALUES TO OBMINQO
           ELSE IF EIBAID = KIKENTER
               PERFORM SHOW-ACCOUNT
           ELSE
               MOVE LOW-VALUES TO OBMINQO
               MOVE 'USE ENTER OR PF3.' TO IMSGO.
           EXEC KICKS SEND MAP('OBMINQ') MAPSET('OBSINQ')
               FROM(OBMINQO) ERASE
           END-EXEC.
           MOVE 'D' TO CA-MODE.
           EXEC KICKS RETURN TRANSID('OBIN')
               COMMAREA(OB-COMM) LENGTH(80)
           END-EXEC.
       GO-MENU.
           MOVE SPACES TO OB-COMM.
           MOVE 'N' TO CA-MODE.
           MOVE OB-COMM TO KIKCOMMAREA.
           EXEC KICKS XCTL PROGRAM('OBMENU')
               COMMAREA(KIKCOMMAREA) LENGTH(80)
           END-EXEC.
      *    CHOSEN IN THE CUSTOMER SEARCH (OBCUS).
       SHOW-CHOSEN.
           MOVE CA-REQ-ID TO WS-ACCT.
           MOVE LOW-VALUES TO OBMINQO.
           MOVE WS-ACCT TO ACCTO.
           PERFORM CHECK-ACCESS.
           MOVE SPACES TO CA-REQ-ID.
       SHOW-ACCOUNT.
           MOVE LOW-VALUES TO OBMINQI.
           EXEC KICKS RECEIVE MAP('OBMINQ') MAPSET('OBSINQ')
               INTO(OBMINQI) NOHANDLE
           END-EXEC.
           MOVE ACCTI TO WS-ACCT.
           TRANSFORM WS-ACCT FROM LOW-VALUES TO SPACES.
           MOVE LOW-VALUES TO OBMINQO.
           MOVE WS-ACCT TO ACCTO.
           IF WS-ACCT NOT NUMERIC
               MOVE 'TYPE A 10 DIGIT ACCOUNT NUMBER.' TO IMSGO
           ELSE
               PERFORM CHECK-ACCESS.
       CHECK-ACCESS.
           MOVE SPACES TO AUTH-COMM.
           MOVE WS-ACCT TO AU-ACCT.
           MOVE SPACES TO AU-OWNER.
           EXEC KICKS LINK PROGRAM('OBAUTH')
               COMMAREA(AUTH-COMM) LENGTH(30)
           END-EXEC.
           IF AU-ANSWER = 'Y'
               PERFORM CHECK-VIEW
           ELSE IF AU-ANSWER = 'N'
               MOVE 'YOU ARE NOT AUTHORIZED FOR THIS ACCOUNT.' TO IMSGO
           ELSE
               MOVE 'ACCESS LIST NOT AVAILABLE. ASK THE OPERATOR.'
                   TO IMSGO.
      *    NO DATA WHILE OBDONE HAS NOT FINISHED (PENDREC, STATUS C).
       CHECK-VIEW.
           MOVE ZEROS TO WS-KEY.
           EXEC KICKS READ DATASET('PENDING') INTO(PEND-REC)
               RIDFLD(WS-KEY) RESP(WS-RESP)
           END-EXEC.
           MOVE PN-BUS-DATE TO WS-VIEW-DATE.
           IF WS-RESP NOT = KIKRESP(NORMAL)
               MOVE 'PENDING REQUESTS NOT AVAILABLE NOW. TRY AGAIN.'
                   TO IMSGO
           ELSE IF PN-REASON = 'UPD'
               MOVE
                 'CLOSED: BALANCES ARE BEING UPDATED. ASK THE OPERATOR.'
                   TO IMSGO
           ELSE
               PERFORM READ-ACCOUNT.
       READ-ACCOUNT.
           EXEC KICKS READ DATASET('ACCTONL') INTO(ACCT-REC)
               RIDFLD(WS-ACCT) RESP(WS-RESP)
           END-EXEC.
           IF WS-RESP = KIKRESP(NORMAL)
               PERFORM SHOW-BALANCE
               PERFORM SHOW-PENDING
           ELSE IF WS-RESP = KIKRESP(NOTFND)
               MOVE 'ACCOUNT NOT FOUND.' TO IMSGO
           ELSE
               MOVE 'ACCOUNT FILE NOT AVAILABLE NOW. TRY AGAIN.'
                   TO IMSGO.
       SHOW-BALANCE.
           MOVE AC-CUST-ID TO CUSTO.
           IF AC-TYPE = 'S'
               MOVE 'SAVINGS' TO ATYPEO
           ELSE
               MOVE 'CURRENT' TO ATYPEO.
           IF AC-STATUS = 'A'
               MOVE 'ACTIVE' TO ASTATO
           ELSE IF AC-STATUS = 'F'
               MOVE 'FROZEN' TO ASTATO
           ELSE
               MOVE 'CLOSED' TO ASTATO.
           MOVE AC-LAST-ACT TO LACTO.
           MOVE AC-BALANCE TO WS-MONEY.
           MOVE WS-MONEY TO BALO.
           MOVE AC-OD-LIMIT TO WS-MONEY.
           MOVE WS-MONEY TO ODLO.
      * EBCDIC: 'ON...' SORTS BEFORE THE CONTROL RECORD '000000000000'.
      * KICKS GIVES ENDFILE, NOT NOTFND, TO A BROWSE AFTER THE LAST KEY.
      * ANY OTHER ERROR: SHOW NO TOTALS, NEVER PARTIAL ONES.
       SHOW-PENDING.
           MOVE ZERO TO WS-OUT-TOTAL WS-IN-TOTAL WS-OUT-COUNT
               WS-IN-COUNT WS-READS.
           MOVE SPACES TO WS-LINES.
           MOVE 'N' TO WS-EOF.
           MOVE 'ON0000000000' TO WS-KEY.
           EXEC KICKS STARTBR DATASET('PENDING') RIDFLD(WS-KEY)
               GTEQ RESP(WS-RESP)
           END-EXEC.
           IF WS-RESP = KIKRESP(NORMAL)
               PERFORM READ-NEXT
               PERFORM COUNT-REQUEST UNTIL WS-EOF NOT = 'N'
               EXEC KICKS ENDBR DATASET('PENDING') END-EXEC
           ELSE IF WS-RESP NOT = KIKRESP(ENDFILE)
               MOVE 'X' TO WS-EOF.
           IF WS-EOF = 'X'
               MOVE SPACES TO BALO
               MOVE 'PENDING REQUESTS NOT AVAILABLE NOW. TRY AGAIN.'
                   TO IMSGO
           ELSE IF WS-EOF = 'B'
               PERFORM SHOW-NO-TOTALS
           ELSE
               PERFORM SHOW-TOTALS.
       SHOW-NO-TOTALS.
           MOVE WS-VIEW-DATE TO WT-DATE.
           IF WS-VIEW-DATE = SPACES MOVE 'NO DAY' TO WT-DATE.
           MOVE WS-TOO-MANY TO IMSGO.
       READ-NEXT.
           EXEC KICKS READNEXT DATASET('PENDING') INTO(PEND-REC)
               RIDFLD(WS-KEY) RESP(WS-RESP)
           END-EXEC.
           IF WS-RESP = KIKRESP(ENDFILE)
               MOVE 'Y' TO WS-EOF
           ELSE IF WS-RESP NOT = KIKRESP(NORMAL)
               MOVE 'X' TO WS-EOF
           ELSE
               ADD 1 TO WS-READS
               IF WS-READS > WS-MAX-READS MOVE 'B' TO WS-EOF.
       COUNT-REQUEST.
           IF PN-ACCT = WS-ACCT OR PN-TO-ACCT = WS-ACCT
               PERFORM ADD-OWN-LINE
               IF PN-STATUS = 'P' OR PN-STATUS = 'E'
                   PERFORM ADD-TOTAL.
           PERFORM READ-NEXT.
      *    A TELLER SEES THE TOTALS OF ALL REQUESTS OF THE ACCOUNT, BUT
      *    ONLY HIS OWN REQUESTS ONE BY ONE.
       ADD-OWN-LINE.
           MOVE EIBUSRID TO WS-USER.
           IF AU-ROLE = 'S' OR PN-USER = WS-USER PERFORM ADD-LINE.
       ADD-TOTAL.
           IF PN-ACCT = WS-ACCT AND PN-TYPE NOT = 'DEP'
               ADD PN-AMOUNT TO WS-OUT-TOTAL
               ADD 1 TO WS-OUT-COUNT
           ELSE
               ADD PN-AMOUNT TO WS-IN-TOTAL
               ADD 1 TO WS-IN-COUNT.
       ADD-LINE.
           MOVE PN-ID TO NL-ID.
           MOVE PN-ACCT TO NL-FROM.
           MOVE PN-TO-ACCT TO NL-TO.
           IF PN-TYPE = 'WDL' MOVE 'CASH' TO NL-TO.
           IF PN-TYPE = 'DEP'
               MOVE 'CASH' TO NL-FROM
               MOVE PN-ACCT TO NL-TO.
           MOVE PN-AMOUNT TO NL-AMOUNT.
           MOVE PN-REASON TO NL-REASON.
           IF PN-STATUS = 'A'
               MOVE 'POSTED' TO NL-STATUS
           ELSE IF PN-STATUS = 'R'
               MOVE 'REJECTED' TO NL-STATUS
           ELSE IF PN-STATUS = 'E'
               MOVE 'IN BATCH' TO NL-STATUS
           ELSE
               MOVE 'PENDING' TO NL-STATUS.
           MOVE WS-LINE (2) TO WS-LINE (1).
           MOVE WS-LINE (3) TO WS-LINE (2).
           MOVE WS-LINE (4) TO WS-LINE (3).
           MOVE WS-LINE (5) TO WS-LINE (4).
           MOVE WS-NEW-LINE TO WS-LINE (5).
       SHOW-TOTALS.
           MOVE WS-OUT-TOTAL TO WS-MONEY.
           MOVE WS-MONEY TO POUTO.
           MOVE WS-IN-TOTAL TO WS-MONEY.
           MOVE WS-MONEY TO PINO.
           MOVE WS-OUT-COUNT TO WS-COUNT.
           MOVE WS-COUNT TO NOUTO.
           MOVE WS-IN-COUNT TO WS-COUNT.
           MOVE WS-COUNT TO NINO.
           MOVE WS-LINE (1) TO LINE1O.
           MOVE WS-LINE (2) TO LINE2O.
           MOVE WS-LINE (3) TO LINE3O.
           MOVE WS-LINE (4) TO LINE4O.
           MOVE WS-LINE (5) TO LINE5O.
           MOVE WS-VIEW-DATE TO WA-DATE.
           MOVE WS-AS-OF TO IMSGO.
           IF WS-VIEW-DATE = SPACES
               MOVE 'BALANCES AS LOADED, NO BUSINESS DAY YET' TO IMSGO.
