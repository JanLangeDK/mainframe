       IDENTIFICATION DIVISION.
       PROGRAM-ID. OBCUS.
      * ONLINE BANKING: CUSTOMER SEARCH (TRANSACTION OBCU, D-035).
      * READ-ONLY. FINDS CUSTOMERS BY NUMBER OR BY THE BEGINNING OF THE
      * NAME AND LISTS THEIR ACCOUNTS, ONE LINE EACH, BUT ONLY ACCOUNTS
      * THE USER MAY SEE (OBAUTH). A CUSTOMER WITHOUT ONE IS NOT FOUND.
      * A LINE NUMBER OPENS THE ACCOUNT INQUIRY; THAT ASKS OBAUTH AGAIN.
       ENVIRONMENT DIVISION.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  OB-COMM COPY OBCOMM.
       01  ACCT-REC COPY ACCTREC.
       01  CUST-REC COPY CUSTREC.
       01  PEND-REC COPY PENDREC.
       01  AUTH-COMM COPY AUTHCOM.
       01  WS-RESP                     PIC S9(4) COMP.
       01  WS-KEY                      PIC X(10).
       01  WS-CTL-KEY                  PIC X(12) VALUE '000000000000'.
       01  WS-EOF                      PIC X.
      *        N GO ON   Y END   X FILE ERROR   B TOO MANY ACCOUNTS
      *        M MORE LINES THAN THE SCREEN HAS
      *    MORE ACCOUNTS THAN THIS ARE NOT SEARCHED.
       01  WS-MAX-READS                PIC S9(8) COMP VALUE +1000.
       01  WS-READS                    PIC S9(8) COMP.
       01  WS-SEARCH.
           05  WS-FROM-NAME            PIC X(30).
           05  WS-NUMBER REDEFINES WS-FROM-NAME.
               10  WS-CUST-NO          PIC X(8).
               10  WS-NO-REST          PIC X(22).
      *    THE TEXT WITH HIGH VALUES AFTER IT: THE LAST NAME THAT FITS
       01  WS-TO-NAME                  PIC X(30).
       01  WS-TO-CHARS REDEFINES WS-TO-NAME.
           05  WS-TO-CH                PIC X OCCURS 30 TIMES.
       01  WS-I                        PIC S9(4) COMP.
       01  WS-SEL                      PIC XX.
       01  WS-SEL-CHARS REDEFINES WS-SEL.
           05  WS-SEL-1                PIC X.
           05  WS-SEL-2                PIC X.
       01  WS-SEL-NO REDEFINES WS-SEL  PIC 99.
       01  WS-WANTED                   PIC S9(4) COMP.
       01  WS-FOUND                    PIC S9(4) COMP.
       01  WS-CHOSEN                   PIC X(10).
       01  WS-ROLE                     PIC X.
       01  WS-FIRST-CUST               PIC X(8).
       01  WS-ONE-CUST                 PIC X.
       01  WS-LINES.
           05  WS-LINE                 PIC X(76) OCCURS 10 TIMES.
       01  WS-NEW-LINE.
           05  NL-NO                   PIC Z9.
           05  FILLER                  PIC X VALUE SPACE.
           05  NL-CUST                 PIC X(8).
           05  FILLER                  PIC X VALUE SPACE.
           05  NL-NAME                 PIC X(30).
           05  FILLER                  PIC X VALUE SPACE.
           05  NL-ACCT                 PIC X(10).
           05  FILLER                  PIC X VALUE SPACE.
           05  NL-TYPE                 PIC X(7).
           05  FILLER                  PIC X VALUE SPACE.
           05  NL-STATUS               PIC X(6).
           05  FILLER                  PIC X(8) VALUE SPACES.
       01  WS-DETAIL-1.
           05  FILLER                  PIC X(9) VALUE 'CUSTOMER '.
           05  D1-CUST                 PIC X(8).
           05  FILLER                  PIC XX VALUE SPACES.
           05  D1-NAME                 PIC X(30).
           05  FILLER                  PIC XX VALUE SPACES.
           05  D1-STATUS               PIC X(10).
           05  FILLER                  PIC X(15) VALUE SPACES.
       01  WS-DETAIL-2.
           05  D2-ADDR-1               PIC X(30).
           05  FILLER                  PIC X VALUE SPACE.
           05  D2-ADDR-2               PIC X(30).
           05  FILLER                  PIC X VALUE SPACE.
           05  D2-ADDR-3               PIC X(14).
       COPY OBSCUS.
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
           PERFORM CHECK-VIEW.
           MOVE SPACES TO WS-SEARCH WS-SEL.
           IF CA-MODE = 'N' OR EIBAID = KIKCLEAR
               MOVE LOW-VALUES TO OBMCUSO
           ELSE IF EIBAID = KIKENTER
               PERFORM READ-SEARCH
           ELSE
               MOVE LOW-VALUES TO OBMCUSO
               MOVE 'USE ENTER OR PF3.' TO CMSGO.
           EXEC KICKS SEND MAP('OBMCUS') MAPSET('OBSCUS')
               FROM(OBMCUSO) ERASE
           END-EXEC.
           MOVE 'D' TO CA-MODE.
           EXEC KICKS RETURN TRANSID('OBCU')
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
           MOVE AU-ROLE TO WS-ROLE.
      *    NO DATA WHILE OBDONE HAS NOT FINISHED (PENDREC, STATUS C).
       CHECK-VIEW.
           EXEC KICKS READ DATASET('PENDING') INTO(PEND-REC)
               RIDFLD(WS-CTL-KEY) RESP(WS-RESP)
           END-EXEC.
           IF WS-RESP NOT = KIKRESP(NORMAL)
               MOVE 'CUSTOMERS ARE NOT AVAILABLE NOW. TRY AGAIN.'
                   TO CA-MSG
               PERFORM GO-MENU.
           IF PN-REASON = 'UPD'
               MOVE
                 'CLOSED: BALANCES ARE BEING UPDATED. ASK THE OPERATOR.'
                   TO CA-MSG
               PERFORM GO-MENU.
       READ-SEARCH.
           MOVE LOW-VALUES TO OBMCUSI.
           EXEC KICKS RECEIVE MAP('OBMCUS') MAPSET('OBSCUS')
               INTO(OBMCUSI) NOHANDLE
           END-EXEC.
           MOVE SRCHI TO WS-SEARCH.
           MOVE SELI TO WS-SEL.
           TRANSFORM WS-SEARCH FROM LOW-VALUES TO SPACES.
           TRANSFORM WS-SEL FROM LOW-VALUES TO SPACES.
           MOVE LOW-VALUES TO OBMCUSO.
           MOVE WS-SEARCH TO SRCHO.
           PERFORM CHECK-SELECTION.
           IF WS-SEARCH = SPACES
               MOVE 'TYPE THE BEGINNING OF A NAME, OR A NUMBER.'
                   TO CMSGO
           ELSE
               PERFORM SEARCH-ACCOUNTS
               PERFORM SHOW-RESULT.
      *    WS-WANTED: ZERO NO SELECTION, -1 NOT A LINE NUMBER.
       CHECK-SELECTION.
           IF WS-SEL-2 = SPACE
               MOVE WS-SEL-1 TO WS-SEL-2
               MOVE SPACE TO WS-SEL-1.
           IF WS-SEL-1 = SPACE MOVE '0' TO WS-SEL-1.
           MOVE -1 TO WS-WANTED.
           IF WS-SEL-2 = SPACE
               MOVE ZERO TO WS-WANTED
           ELSE IF WS-SEL NUMERIC
               IF WS-SEL-NO > ZERO AND WS-SEL-NO < 11
                   MOVE WS-SEL-NO TO WS-WANTED.
      *
      *    EVERY ACCOUNT IS LOOKED AT: MAY THE USER SEE IT, AND IS IT OF
      *    A CUSTOMER THAT FITS? IN THIS ORDER, SO THAT THE TIME TELLS A
      *    TELLER NOTHING ABOUT ACCOUNTS OF OTHERS.
       SEARCH-ACCOUNTS.
           MOVE WS-FROM-NAME TO WS-TO-NAME.
           PERFORM FILL-HIGH VARYING WS-I FROM 30 BY -1
               UNTIL WS-TO-CH (WS-I) NOT = SPACE.
           MOVE ZERO TO WS-READS WS-FOUND.
           MOVE SPACES TO WS-LINES CU-ID WS-CHOSEN.
           MOVE 'Y' TO WS-ONE-CUST.
           MOVE 'N' TO WS-EOF.
           MOVE ZEROS TO WS-KEY.
           EXEC KICKS STARTBR DATASET('ACCTONL') RIDFLD(WS-KEY)
               GTEQ RESP(WS-RESP)
           END-EXEC.
           IF WS-RESP = KIKRESP(NORMAL)
               PERFORM READ-NEXT
               PERFORM LOOK-AT-ONE UNTIL WS-EOF NOT = 'N'
               EXEC KICKS ENDBR DATASET('ACCTONL') END-EXEC
           ELSE IF WS-RESP NOT = KIKRESP(ENDFILE)
               MOVE 'X' TO WS-EOF.
       FILL-HIGH.
           MOVE HIGH-VALUE TO WS-TO-CH (WS-I).
       READ-NEXT.
           EXEC KICKS READNEXT DATASET('ACCTONL') INTO(ACCT-REC)
               RIDFLD(WS-KEY) RESP(WS-RESP)
           END-EXEC.
           IF WS-RESP = KIKRESP(ENDFILE)
               MOVE 'Y' TO WS-EOF
           ELSE IF WS-RESP NOT = KIKRESP(NORMAL)
               MOVE 'X' TO WS-EOF
           ELSE
               ADD 1 TO WS-READS
               IF WS-READS > WS-MAX-READS MOVE 'B' TO WS-EOF.
       LOOK-AT-ONE.
           MOVE 'Y' TO AU-ANSWER.
           IF WS-ROLE NOT = 'S' PERFORM CHECK-ACCOUNT.
           IF WS-EOF = 'N' AND AU-ANSWER = 'Y'
               PERFORM CHECK-CUSTOMER.
           IF WS-EOF = 'N' PERFORM READ-NEXT.
       CHECK-CUSTOMER.
           IF AC-CUST-ID NOT = CU-ID PERFORM READ-CUSTOMER.
           IF WS-EOF = 'N'
               IF CU-ID = WS-CUST-NO AND WS-NO-REST = SPACES
                   PERFORM TAKE-LINE
               ELSE IF CU-NAME NOT < WS-FROM-NAME
                   AND CU-NAME NOT > WS-TO-NAME
                   PERFORM TAKE-LINE.
       TAKE-LINE.
           IF WS-FOUND = 10
               MOVE 'M' TO WS-EOF
           ELSE
               PERFORM ADD-LINE.
      *    NO CUSTOMER RECORD: ONLY ITS NUMBER FINDS THE ACCOUNT.
       READ-CUSTOMER.
           EXEC KICKS READ DATASET('CUSTONL') INTO(CUST-REC)
               RIDFLD(AC-CUST-ID) RESP(WS-RESP)
           END-EXEC.
           IF WS-RESP = KIKRESP(NOTFND)
               MOVE SPACES TO CUST-REC
               MOVE AC-CUST-ID TO CU-ID
           ELSE IF WS-RESP NOT = KIKRESP(NORMAL)
               MOVE 'X' TO WS-EOF.
       CHECK-ACCOUNT.
           MOVE SPACES TO AUTH-COMM.
           MOVE AC-NO TO AU-ACCT.
           PERFORM ASK-ACCESS.
           IF AU-ANSWER = 'X' MOVE 'X' TO WS-EOF.
       ADD-LINE.
           ADD 1 TO WS-FOUND.
           IF WS-FOUND = WS-WANTED MOVE AC-NO TO WS-CHOSEN.
           IF WS-FOUND = 1
               MOVE CU-ID TO WS-FIRST-CUST
               PERFORM BUILD-DETAIL.
           IF CU-ID NOT = WS-FIRST-CUST MOVE 'N' TO WS-ONE-CUST.
           MOVE WS-FOUND TO NL-NO.
           MOVE CU-ID TO NL-CUST.
           MOVE CU-NAME TO NL-NAME.
           MOVE AC-NO TO NL-ACCT.
           MOVE 'CURRENT' TO NL-TYPE.
           IF AC-TYPE = 'S' MOVE 'SAVINGS' TO NL-TYPE.
           MOVE 'CLOSED' TO NL-STATUS.
           IF AC-STATUS = 'A' MOVE 'ACTIVE' TO NL-STATUS.
           IF AC-STATUS = 'F' MOVE 'FROZEN' TO NL-STATUS.
           MOVE WS-NEW-LINE TO WS-LINE (WS-FOUND).
       BUILD-DETAIL.
           MOVE CU-ID TO D1-CUST.
           MOVE CU-NAME TO D1-NAME.
           MOVE 'EXITED' TO D1-STATUS.
           IF CU-STATUS = SPACE MOVE 'NO RECORD' TO D1-STATUS.
           IF CU-STATUS = 'A' MOVE 'ACTIVE' TO D1-STATUS.
           MOVE CU-ADDR (1) TO D2-ADDR-1.
           MOVE CU-ADDR (2) TO D2-ADDR-2.
           MOVE CU-ADDR (3) TO D2-ADDR-3.
      *
      *    AFTER A FILE ERROR OR AT THE LIMIT: NOTHING, NEVER A PART.
       SHOW-RESULT.
           IF WS-EOF = 'X'
               MOVE 'CUSTOMERS ARE NOT AVAILABLE NOW. TRY AGAIN.'
                   TO CMSGO
           ELSE IF WS-EOF = 'B'
               MOVE 'TOO MANY ACCOUNTS TO SEARCH. USE MENU OPTION 1.'
                   TO CMSGO
           ELSE IF WS-CHOSEN NOT = SPACES
               PERFORM GO-INQUIRY
           ELSE IF WS-FOUND = ZERO
               MOVE 'NO CUSTOMER FOUND WITH AN ACCOUNT YOU MAY SEE.'
                   TO CMSGO
           ELSE
               PERFORM SHOW-LINES.
       GO-INQUIRY.
           MOVE 'A' TO CA-MODE.
           MOVE WS-CHOSEN TO CA-REQ-ID.
           MOVE OB-COMM TO KIKCOMMAREA.
           EXEC KICKS XCTL PROGRAM('OBINQ')
               COMMAREA(KIKCOMMAREA) LENGTH(80)
           END-EXEC.
       SHOW-LINES.
           IF WS-ONE-CUST = 'Y' AND WS-EOF NOT = 'M'
               MOVE WS-DETAIL-1 TO DET1O
               MOVE WS-DETAIL-2 TO DET2O.
           MOVE WS-LINE (1) TO LIN01O.
           MOVE WS-LINE (2) TO LIN02O.
           MOVE WS-LINE (3) TO LIN03O.
           MOVE WS-LINE (4) TO LIN04O.
           MOVE WS-LINE (5) TO LIN05O.
           MOVE WS-LINE (6) TO LIN06O.
           MOVE WS-LINE (7) TO LIN07O.
           MOVE WS-LINE (8) TO LIN08O.
           MOVE WS-LINE (9) TO LIN09O.
           MOVE WS-LINE (10) TO LIN10O.
           IF WS-EOF = 'M'
               MOVE
           'THERE ARE MORE. TYPE MORE OF THE NAME, OR USE OPTION 1.'
                   TO CMSGO.
           IF WS-WANTED NOT = ZERO
               MOVE 'LINE NO: TYPE A NUMBER FROM THE LIST.' TO CMSGO.
