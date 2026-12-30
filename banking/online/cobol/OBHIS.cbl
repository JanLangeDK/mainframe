       IDENTIFICATION DIVISION.
       PROGRAM-ID. OBHIS.
      * ONLINE BANKING: HISTORY, STATEMENTS AND THE EXCEPTION REPORT
      * (TRANSACTION OBHI, D-037). READ-ONLY: TURNS THE PAGES OF THE
      * LINES THAT OBPUB MADE FROM THE BATCH RESULTS. THE USER'S RIGHTS
      * (OBAUTH) ARE CHECKED FOR EVERY PAGE.
       ENVIRONMENT DIVISION.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  OB-COMM COPY OBCOMM.
       01  RPT-REC COPY RPTREC.
       01  PEND-REC COPY PENDREC.
       01  AUTH-COMM COPY AUTHCOM.
       01  WS-RESP                     PIC S9(4) COMP.
       01  WS-CTL-KEY                  PIC X(12) VALUE '000000000000'.
       01  WS-KEY.
           05  WK-GROUP.
               10  WK-ACCT             PIC X(10).
               10  WK-KIND             PIC X.
           05  WK-NEWEST               PIC 9(8).
           05  WK-LINE                 PIC 9(7).
       01  WS-GROUP                    PIC X(11).
       01  WS-USER                     PIC X(8).
       01  WS-ROLE                     PIC X.
       01  WS-EOF                      PIC X.
      *        N GO ON   Y END OF THE LIST   X FILE ERROR
      *        M MORE LINES FOLLOW THIS PAGE
      *    15 LINES ON A PAGE. FURTHER BACK THAN THE LAST PAGE: BY DATE.
       01  WS-MAX-PAGE                 PIC S9(4) COMP VALUE +60.
       01  WS-PAGE                     PIC S9(4) COMP.
       01  WS-PAGE-X                   PIC X(3).
       01  WS-PAGE-9 REDEFINES WS-PAGE-X PIC 9(3).
       01  WS-SKIP                     PIC S9(4) COMP.
       01  WS-SHOWN                    PIC S9(4) COMP.
       01  WS-BEFORE                   PIC X.
      *        Y THERE ARE LINES ON EARLIER PAGES
       01  WS-INPUT.
           05  WS-ACCT                 PIC X(10).
           05  WS-KIND                 PIC X.
           05  WS-DATE.
               10  WS-MONTH            PIC X(6).
               10  WS-DAY              PIC XX.
           05  WS-DATE-9 REDEFINES WS-DATE PIC 9(8).
       01  WS-DAY-TEXT.
           05  FILLER                  PIC X(9) VALUE 'LAST DAY '.
           05  WD-DATE                 PIC X(8).
       01  WS-MSG                      PIC X(76).
       01  WS-LINES.
           05  WS-LINE                 PIC X(78) OCCURS 15 TIMES.
       COPY OBSHIS.
       COPY KIKAID.
       LINKAGE SECTION.
       01  KIKCOMMAREA                 PIC X(80).
       PROCEDURE DIVISION.
       MAIN-LOGIC.
           MOVE SPACES TO OB-COMM.
           MOVE 'N' TO CA-MODE.
           IF EIBCALEN > ZERO MOVE KIKCOMMAREA TO OB-COMM.
           IF CA-MODE NOT = 'N' AND EIBAID = KIKPF3
               MOVE SPACES TO CA-MSG
               PERFORM GO-MENU.
           PERFORM CHECK-USER.
           MOVE AU-ROLE TO WS-ROLE.
           PERFORM CHECK-VIEW.
           MOVE SPACES TO WS-INPUT WS-MSG WS-LINES.
           MOVE 'H' TO WS-KIND.
           MOVE 1 TO WS-PAGE.
           IF CA-MODE = 'D' AND EIBAID NOT = KIKCLEAR
               PERFORM READ-INPUT.
           PERFORM SEND-PAGE.
           MOVE 'D' TO CA-MODE.
           EXEC KICKS RETURN TRANSID('OBHI')
               COMMAREA(OB-COMM) LENGTH(80)
           END-EXEC.
       GO-MENU.
           MOVE SPACES TO CA-REQ-ID.
           MOVE 'N' TO CA-MODE.
           IF EIBCALEN = ZERO
               EXEC KICKS SEND CONTROL ERASE FREEKB END-EXEC
               EXEC KICKS RETURN END-EXEC.
           MOVE OB-COMM TO KIKCOMMAREA.
           EXEC KICKS XCTL PROGRAM('OBMENU')
               COMMAREA(KIKCOMMAREA) LENGTH(80)
           END-EXEC.
       ASK-ACCESS.
           EXEC KICKS LINK PROGRAM('OBAUTH')
               COMMAREA(AUTH-COMM) LENGTH(30)
           END-EXEC.
       CHECK-USER.
           MOVE SPACES TO AUTH-COMM.
           PERFORM ASK-ACCESS.
           IF AU-ANSWER NOT = 'Y'
               MOVE 'YOU ARE NOT AUTHORIZED FOR ONLINE BANKING.'
                   TO CA-MSG
               PERFORM GO-MENU.
      *    NO DATA WHILE OBDONE HAS NOT FINISHED (PENDREC, STATUS C).
       CHECK-VIEW.
           EXEC KICKS READ DATASET('PENDING') INTO(PEND-REC)
               RIDFLD(WS-CTL-KEY) RESP(WS-RESP)
           END-EXEC.
           IF WS-RESP NOT = KIKRESP(NORMAL)
               MOVE 'HISTORY IS NOT AVAILABLE NOW. TRY AGAIN.'
                   TO CA-MSG
               PERFORM GO-MENU.
           IF PN-REASON = 'UPD'
               MOVE
                 'CLOSED: BALANCES ARE BEING UPDATED. ASK THE OPERATOR.'
                   TO CA-MSG
               PERFORM GO-MENU.
       READ-INPUT.
           MOVE LOW-VALUES TO OBMHISI.
           EXEC KICKS RECEIVE MAP('OBMHIS') MAPSET('OBSHIS')
               INTO(OBMHISI) NOHANDLE
           END-EXEC.
           MOVE HACCTI TO WS-ACCT.
           MOVE HKINDI TO WS-KIND.
           MOVE HDATEI TO WS-DATE.
           TRANSFORM WS-INPUT FROM LOW-VALUES TO SPACES.
           IF WS-KIND = SPACE MOVE 'H' TO WS-KIND.
           MOVE HPAGEI TO WS-PAGE-X.
           IF WS-PAGE-X NUMERIC MOVE WS-PAGE-9 TO WS-PAGE.
           IF EIBAID = KIKENTER
               MOVE 1 TO WS-PAGE
           ELSE IF EIBAID = KIKPF8
               ADD 1 TO WS-PAGE
           ELSE IF EIBAID = KIKPF7
               SUBTRACT 1 FROM WS-PAGE
           ELSE
               MOVE 'USE ENTER, PF7, PF8 OR PF3.' TO WS-MSG.
           IF WS-PAGE < 1 MOVE 1 TO WS-PAGE.
           PERFORM CHECK-INPUT.
           IF WS-MSG = SPACES PERFORM READ-PAGE.
       CHECK-INPUT.
           IF WS-MSG NOT = SPACES
               NEXT SENTENCE
           ELSE IF WS-PAGE > WS-MAX-PAGE
               MOVE WS-MAX-PAGE TO WS-PAGE
               MOVE 'TYPE AN EARLIER DATE TO GO FURTHER BACK.'
                   TO WS-MSG
               IF WS-KIND NOT = 'H'
                   MOVE 'THE REST IS ONLY IN THE PRINTED REPORT.'
                       TO WS-MSG
               ELSE
                   NEXT SENTENCE
           ELSE IF WS-KIND = 'X' OR WS-KIND = 'R'
               PERFORM CHECK-SUPERVISOR
           ELSE IF WS-KIND NOT = 'H' AND WS-KIND NOT = 'S'
               MOVE 'LIST: TYPE H, S, R OR X.' TO WS-MSG
           ELSE IF WS-ACCT NOT NUMERIC
               MOVE 'TYPE A 10 DIGIT ACCOUNT NUMBER.' TO WS-MSG
           ELSE
               PERFORM CHECK-ACCOUNT.
           PERFORM CHECK-DATE.
       CHECK-SUPERVISOR.
           MOVE '0000000000' TO WK-ACCT.
           IF WS-ROLE NOT = 'S'
               MOVE 'ONLY A SUPERVISOR MAY SEE THIS REPORT.'
                   TO WS-MSG.
       CHECK-ACCOUNT.
           MOVE WS-ACCT TO WK-ACCT.
           MOVE SPACES TO AUTH-COMM.
           MOVE WS-ACCT TO AU-ACCT.
           PERFORM ASK-ACCESS.
           IF AU-ANSWER = 'N'
               MOVE 'YOU ARE NOT AUTHORIZED FOR THIS ACCOUNT.'
                   TO WS-MSG
           ELSE IF AU-ANSWER NOT = 'Y'
               MOVE 'ACCESS LIST NOT AVAILABLE. ASK THE OPERATOR.'
                   TO WS-MSG.
      *    A MONTH MEANS ITS LAST DAY. NEWEST DAY FIRST: SEE RPTREC.
       CHECK-DATE.
           MOVE ZERO TO WK-NEWEST.
           IF WS-DATE NOT = SPACES
               IF WS-DAY = SPACES MOVE '31' TO WS-DAY.
           IF WS-DATE = SPACES
               NEXT SENTENCE
           ELSE IF WS-DATE NUMERIC
               SUBTRACT WS-DATE-9 FROM 99999999 GIVING WK-NEWEST
           ELSE IF WS-MSG = SPACES
               MOVE 'FROM DATE: TYPE YYYYMMDD OR YYYYMM.' TO WS-MSG.
      *
       READ-PAGE.
           MOVE WS-KIND TO WK-KIND.
           MOVE ZERO TO WK-LINE WS-SHOWN.
           MOVE WK-GROUP TO WS-GROUP.
           COMPUTE WS-SKIP = (WS-PAGE - 1) * 15.
           MOVE EIBUSRID TO WS-USER.
           MOVE 'N' TO WS-EOF WS-BEFORE.
           EXEC KICKS STARTBR DATASET('REPORTS') RIDFLD(WS-KEY)
               GTEQ RESP(WS-RESP)
           END-EXEC.
           IF WS-RESP = KIKRESP(NORMAL)
               PERFORM READ-NEXT
               PERFORM TAKE-LINE UNTIL WS-EOF NOT = 'N'
               EXEC KICKS ENDBR DATASET('REPORTS') END-EXEC
           ELSE IF WS-RESP NOT = KIKRESP(NOTFND)
               AND WS-RESP NOT = KIKRESP(ENDFILE)
               MOVE 'X' TO WS-EOF.
           PERFORM PAGE-MESSAGE.
       READ-NEXT.
           EXEC KICKS READNEXT DATASET('REPORTS') INTO(RPT-REC)
               RIDFLD(WS-KEY) RESP(WS-RESP)
           END-EXEC.
           IF WS-RESP = KIKRESP(ENDFILE)
               MOVE 'Y' TO WS-EOF
           ELSE IF WS-RESP NOT = KIKRESP(NORMAL)
               MOVE 'X' TO WS-EOF
           ELSE IF RP-GROUP NOT = WS-GROUP
               MOVE 'Y' TO WS-EOF.
      *    A TELLER DOES NOT SEE REJECTED REQUESTS OF OTHERS (D-033).
       TAKE-LINE.
           IF RP-USER = SPACES OR RP-USER = WS-USER OR WS-ROLE = 'S'
               PERFORM SHOW-LINE.
           IF WS-EOF = 'N' PERFORM READ-NEXT.
       SHOW-LINE.
           IF WS-SKIP > ZERO
               SUBTRACT 1 FROM WS-SKIP
               MOVE 'Y' TO WS-BEFORE
           ELSE IF WS-SHOWN = 15
               MOVE 'M' TO WS-EOF
           ELSE
               ADD 1 TO WS-SHOWN
               MOVE RP-TEXT TO WS-LINE (WS-SHOWN).
       PAGE-MESSAGE.
           IF WS-EOF = 'X'
               MOVE SPACES TO WS-LINES
               MOVE 'HISTORY IS NOT AVAILABLE NOW. TRY AGAIN.'
                   TO WS-MSG
           ELSE IF WS-EOF = 'M'
               MOVE 'MORE: PF8.' TO WS-MSG
           ELSE IF WS-SHOWN > ZERO OR WS-BEFORE = 'Y'
               MOVE 'END OF THE LIST.' TO WS-MSG
           ELSE IF WS-KIND = 'H'
               MOVE 'NO HISTORY.' TO WS-MSG
           ELSE IF WS-KIND = 'S'
               MOVE
           'NO STATEMENT. THE BATCH MAKES ONE AT THE END OF A MONTH.'
                   TO WS-MSG
           ELSE
               MOVE 'NO REPORT.' TO WS-MSG.
      *
       SEND-PAGE.
           MOVE LOW-VALUES TO OBMHISO.
           IF WS-ACCT NOT = SPACES MOVE WS-ACCT TO HACCTO.
           MOVE WS-KIND TO HKINDO.
           IF WS-DATE NOT = SPACES MOVE WS-DATE TO HDATEO.
           MOVE WS-PAGE TO WS-PAGE-9.
           MOVE WS-PAGE-X TO HPAGEO.
           MOVE PN-BUS-DATE TO WD-DATE.
           IF PN-BUS-DATE = SPACES MOVE 'NONE' TO WD-DATE.
           MOVE WS-DAY-TEXT TO HDAYO.
           MOVE WS-LINE (1) TO HLN01O.
           MOVE WS-LINE (2) TO HLN02O.
           MOVE WS-LINE (3) TO HLN03O.
           MOVE WS-LINE (4) TO HLN04O.
           MOVE WS-LINE (5) TO HLN05O.
           MOVE WS-LINE (6) TO HLN06O.
           MOVE WS-LINE (7) TO HLN07O.
           MOVE WS-LINE (8) TO HLN08O.
           MOVE WS-LINE (9) TO HLN09O.
           MOVE WS-LINE (10) TO HLN10O.
           MOVE WS-LINE (11) TO HLN11O.
           MOVE WS-LINE (12) TO HLN12O.
           MOVE WS-LINE (13) TO HLN13O.
           MOVE WS-LINE (14) TO HLN14O.
           MOVE WS-LINE (15) TO HLN15O.
           MOVE WS-MSG TO HMSGO.
           EXEC KICKS SEND MAP('OBMHIS') MAPSET('OBSHIS')
               FROM(OBMHISO) ERASE
           END-EXEC.
