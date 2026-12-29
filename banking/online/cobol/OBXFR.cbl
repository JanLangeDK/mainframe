       IDENTIFICATION DIVISION.
       PROGRAM-ID. OBXFR.
      * ONLINE BANKING PILOT: TRANSFER REQUEST AND RESULT SCREENS
      * (TRANSACTION OBXF). A SUBMITTED TRANSFER IS ONE NEW RECORD IN
      * PENDING, WRITTEN BY ONE WRITE COMMAND. NO BALANCE IS CHANGED:
      * THE BATCH VALIDATES AND POSTS IT.
      * THE REQUEST ID IS ISSUED AND SHOWN BEFORE ANYTHING IS SUBMITTED
      * AND IS THE KEY OF THE RECORD, SO THE SAME REQUEST CAN NEVER BE
      * RECORDED TWICE. IF THE OUTCOME IS UNKNOWN (LINE LOST, ABEND),
      * MENU OPTION 3 WITH THE ID SHOWS THE RECORD OR LETS THE USER
      * FINISH THE REQUEST UNDER THE SAME ID.
       ENVIRONMENT DIVISION.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  OB-COMM COPY OBCOMM.
       01  ACCT-REC COPY ACCTREC.
       01  PEND-REC COPY PENDREC.
       01  WS-RESP                     PIC S9(4) COMP.
       01  WS-CTL-KEY                  PIC X(12) VALUE '000000000000'.
       01  WS-KEY                      PIC X(10).
       01  WS-REQ-ID.
           05  WS-REQ-PREFIX           PIC X(2).
           05  WS-REQ-NO               PIC 9(10).
       01  WS-INPUT.
           05  WS-FROM                 PIC X(10).
           05  WS-TO                   PIC X(10).
           05  WS-AMT                  PIC X(12).
           05  WS-TEXT                 PIC X(24).
       01  WS-AMT-R REDEFINES WS-INPUT.
           05  FILLER                  PIC X(20).
           05  WS-AMT-CH               PIC X OCCURS 12 TIMES.
           05  FILLER                  PIC X(24).
       01  WS-AMOUNT                   PIC 9(9)V99.
       01  WS-WHOLE                    PIC S9(12) COMP-3.
       01  WS-DECIMALS                 PIC S9 COMP-3.
       01  WS-DIGIT                    PIC 9.
       01  WS-DIGITS                   PIC S9(3) COMP-3.
       01  WS-STATE                    PIC X.
      *        L LEADING BLANKS  W WHOLE PART  D DECIMALS  T TRAILING
      *        BLANKS  X NOT AN AMOUNT
       01  WS-I                        PIC S9(4) COMP.
       01  WS-MSG                      PIC X(76).
       01  WS-HEAD                     PIC X(76).
       01  WS-MONEY                    PIC ZZ,ZZZ,ZZZ,ZZ9.99-.
       01  WS-ABSTIME                  PIC S9(15) COMP-3.
       01  WS-SUBMITTED.
           05  WS-SUB-DATE             PIC X(8).
           05  FILLER                  PIC X VALUE SPACE.
           05  WS-SUB-TIME             PIC X(6).
           05  FILLER                  PIC X(4) VALUE ' BY '.
           05  WS-SUB-USER             PIC X(8).
           05  FILLER                  PIC X(4) VALUE ' AT '.
           05  WS-SUB-TERM             PIC X(4).
       01  WS-REASON-LINE.
           05  WR-CODE                 PIC X(4).
           05  WR-TEXT                 PIC X(46).
       COPY OBSXFR.
       COPY OBSRES.
       COPY KIKAID.
       LINKAGE SECTION.
       01  KIKCOMMAREA                 PIC X(80).
       PROCEDURE DIVISION.
       MAIN-LOGIC.
           IF EIBCALEN = ZERO
               MOVE SPACES TO OB-COMM
               MOVE 'N' TO CA-MODE
           ELSE
               MOVE KIKCOMMAREA TO OB-COMM.
           MOVE CA-REQ-ID TO WS-REQ-ID.
           MOVE SPACES TO WS-INPUT WS-MSG.
           IF CA-MODE = 'N'
               PERFORM START-REQUEST
           ELSE IF EIBAID = KIKPF3
               PERFORM GO-MENU
           ELSE IF CA-MODE = 'R' AND EIBAID = KIKPF2
               MOVE SPACES TO WS-REQ-ID
               PERFORM START-REQUEST
           ELSE IF CA-MODE = 'R'
               PERFORM SHOW-RECORDED
           ELSE IF EIBAID = KIKENTER
               PERFORM SUBMIT-REQUEST
           ELSE
               MOVE 'USE ENTER OR PF3.' TO WS-MSG
               PERFORM SEND-REQUEST.
           PERFORM RETURN-HERE.
       RETURN-HERE.
           MOVE WS-REQ-ID TO CA-REQ-ID.
           EXEC KICKS RETURN TRANSID('OBXF')
               COMMAREA(OB-COMM) LENGTH(80)
           END-EXEC.
       GO-MENU.
           MOVE SPACES TO CA-REQ-ID.
           MOVE 'N' TO CA-MODE.
           IF EIBCALEN = ZERO
               EXEC KICKS RETURN END-EXEC.
           MOVE OB-COMM TO KIKCOMMAREA.
           EXEC KICKS XCTL PROGRAM('OBMENU')
               COMMAREA(KIKCOMMAREA) LENGTH(80)
           END-EXEC.
      *
      *    START: A NEW ID, OR A KNOWN ID TYPED ON THE MENU.
       START-REQUEST.
           IF WS-REQ-ID = SPACES
               PERFORM ISSUE-ID
               PERFORM SEND-REQUEST
           ELSE
               PERFORM FIND-REQUEST.
       ISSUE-ID.
           EXEC KICKS READ DATASET('PENDING') INTO(PEND-REC)
               RIDFLD(WS-CTL-KEY) UPDATE RESP(WS-RESP)
           END-EXEC.
           IF WS-RESP NOT = KIKRESP(NORMAL) PERFORM NOT-AVAILABLE.
           ADD 1 TO PN-LAST-NO.
           MOVE 'ON' TO WS-REQ-PREFIX.
           MOVE PN-LAST-NO TO WS-REQ-NO.
           EXEC KICKS REWRITE DATASET('PENDING') FROM(PEND-REC)
               RESP(WS-RESP)
           END-EXEC.
           IF WS-RESP NOT = KIKRESP(NORMAL) PERFORM NOT-AVAILABLE.
       NOT-AVAILABLE.
           MOVE 'TRANSFERS ARE NOT AVAILABLE NOW. TRY AGAIN.'
               TO CA-MSG.
           PERFORM GO-MENU.
       FIND-REQUEST.
           PERFORM CHECK-ID.
           PERFORM READ-REQUEST.
           IF WS-RESP = KIKRESP(NORMAL)
               MOVE 'THIS REQUEST IS RECORDED.' TO WS-HEAD
               PERFORM SEND-RESULT
           ELSE IF WS-RESP = KIKRESP(NOTFND)
               PERFORM CHECK-ISSUED
               MOVE 'NOT RECORDED YET. YOU CAN SUBMIT IT NOW.'
                   TO WS-MSG
               PERFORM SEND-REQUEST
           ELSE
               PERFORM NOT-AVAILABLE.
       CHECK-ID.
           IF WS-REQ-PREFIX NOT = 'ON' OR WS-REQ-NO NOT NUMERIC
               MOVE 'THIS REQUEST ID WAS NEVER ISSUED.' TO CA-MSG
               PERFORM GO-MENU.
       READ-REQUEST.
           EXEC KICKS READ DATASET('PENDING') INTO(PEND-REC)
               RIDFLD(WS-REQ-ID) RESP(WS-RESP)
           END-EXEC.
       CHECK-ISSUED.
           EXEC KICKS READ DATASET('PENDING') INTO(PEND-REC)
               RIDFLD(WS-CTL-KEY) RESP(WS-RESP)
           END-EXEC.
           IF WS-RESP NOT = KIKRESP(NORMAL) PERFORM NOT-AVAILABLE.
           IF WS-REQ-NO = ZERO OR WS-REQ-NO > PN-LAST-NO
               MOVE 'THIS REQUEST ID WAS NEVER ISSUED.' TO CA-MSG
               PERFORM GO-MENU.
      *
      *    SUBMIT: VALIDATE, THEN ONE WRITE.
       SUBMIT-REQUEST.
           PERFORM RECEIVE-REQUEST.
           PERFORM CHECK-INPUT.
           IF WS-MSG = SPACES
               PERFORM RECORD-REQUEST
           ELSE
               PERFORM SEND-REQUEST.
       RECEIVE-REQUEST.
           MOVE LOW-VALUES TO OBMXFRI.
           EXEC KICKS RECEIVE MAP('OBMXFR') MAPSET('OBSXFR')
               INTO(OBMXFRI) NOHANDLE
           END-EXEC.
           MOVE XFROMI TO WS-FROM.
           MOVE XTOI TO WS-TO.
           MOVE XAMTI TO WS-AMT.
           MOVE XTEXTI TO WS-TEXT.
           TRANSFORM WS-INPUT FROM LOW-VALUES TO SPACES.
       CHECK-INPUT.
           PERFORM PARSE-AMOUNT.
           IF WS-FROM NOT NUMERIC
               MOVE 'FROM ACCOUNT: TYPE 10 DIGITS.' TO WS-MSG
           ELSE IF WS-TO NOT NUMERIC
               MOVE 'TO ACCOUNT: TYPE 10 DIGITS.' TO WS-MSG
           ELSE IF WS-FROM = WS-TO
               MOVE 'FROM AND TO ACCOUNT MUST DIFFER.' TO WS-MSG
           ELSE IF WS-STATE = 'X'
               MOVE 'AMOUNT: TYPE IT LIKE 1250.00.'
                   TO WS-MSG
           ELSE IF WS-WHOLE = ZERO
               MOVE 'AMOUNT MUST BE MORE THAN 0.' TO WS-MSG
           ELSE IF WS-WHOLE > 5000000
               MOVE 'AMOUNT MAY BE AT MOST 50000.00.' TO WS-MSG
           ELSE
               COMPUTE WS-AMOUNT = WS-WHOLE / 100
               PERFORM CHECK-ACCOUNTS.
       CHECK-ACCOUNTS.
           MOVE WS-FROM TO WS-KEY.
           PERFORM READ-ACCOUNT.
           IF WS-RESP = KIKRESP(NOTFND)
               MOVE 'FROM ACCOUNT NOT FOUND.' TO WS-MSG
           ELSE IF WS-RESP = KIKRESP(NORMAL) AND AC-STATUS NOT = 'A'
               MOVE 'FROM ACCOUNT IS NOT ACTIVE.' TO WS-MSG.
           IF WS-MSG = SPACES
               MOVE WS-TO TO WS-KEY
               PERFORM READ-ACCOUNT
               IF WS-RESP = KIKRESP(NOTFND)
                   MOVE 'TO ACCOUNT NOT FOUND.' TO WS-MSG
               ELSE IF WS-RESP = KIKRESP(NORMAL)
                   AND AC-STATUS NOT = 'A'
                   MOVE 'TO ACCOUNT IS NOT ACTIVE.' TO WS-MSG.
       READ-ACCOUNT.
           EXEC KICKS READ DATASET('ACCTONL') INTO(ACCT-REC)
               RIDFLD(WS-KEY) RESP(WS-RESP)
           END-EXEC.
           IF WS-RESP NOT = KIKRESP(NORMAL)
               AND WS-RESP NOT = KIKRESP(NOTFND)
               MOVE 'NOT RECORDED: FILE BUSY. PRESS ENTER AGAIN.'
                   TO WS-MSG.
      *
      *    AMOUNT IN CENTS IN WS-WHOLE, WS-STATE = X IF NOT AN AMOUNT.
       PARSE-AMOUNT.
           MOVE ZERO TO WS-WHOLE WS-DECIMALS WS-DIGITS.
           MOVE 'L' TO WS-STATE.
           PERFORM PARSE-CHAR VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 12.
           IF WS-DIGITS = ZERO MOVE 'X' TO WS-STATE.
           PERFORM ADD-ZERO UNTIL WS-DECIMALS NOT < 2.
       PARSE-CHAR.
           IF WS-AMT-CH (WS-I) = SPACE
               PERFORM PARSE-SPACE
           ELSE IF WS-STATE = 'T'
               MOVE 'X' TO WS-STATE
           ELSE IF WS-AMT-CH (WS-I) = '.' AND WS-STATE = 'W'
               MOVE 'D' TO WS-STATE
           ELSE IF WS-AMT-CH (WS-I) NUMERIC
               PERFORM PARSE-DIGIT
           ELSE
               MOVE 'X' TO WS-STATE.
       PARSE-SPACE.
           IF WS-STATE = 'W' OR WS-STATE = 'D' MOVE 'T' TO WS-STATE.
       PARSE-DIGIT.
           MOVE WS-AMT-CH (WS-I) TO WS-DIGIT.
           ADD 1 TO WS-DIGITS.
           IF WS-STATE = 'L' MOVE 'W' TO WS-STATE.
           IF WS-STATE = 'D' ADD 1 TO WS-DECIMALS.
           IF WS-DECIMALS > 2 MOVE 'X' TO WS-STATE.
      *    FAR ABOVE THE LIMIT: STOP, BEFORE HIGH DIGITS GET LOST.
           IF WS-STATE NOT = 'X' AND WS-WHOLE < 10000000
               COMPUTE WS-WHOLE = WS-WHOLE * 10 + WS-DIGIT.
       ADD-ZERO.
           ADD 1 TO WS-DECIMALS.
           COMPUTE WS-WHOLE = WS-WHOLE * 10.
      *
       RECORD-REQUEST.
           PERFORM BUILD-RECORD.
           EXEC KICKS WRITE DATASET('PENDING') FROM(PEND-REC)
               RIDFLD(WS-REQ-ID) RESP(WS-RESP)
           END-EXEC.
           IF WS-RESP = KIKRESP(NORMAL)
               MOVE 'RECORDED. THE NEXT BATCH DAY POSTS IT.' TO WS-HEAD
               PERFORM SEND-RESULT
           ELSE
               PERFORM CHECK-OUTCOME.
      *    THE WRITE FAILED: THE FILE DECIDES WHAT IS TRUE.
       CHECK-OUTCOME.
           PERFORM READ-REQUEST.
           IF WS-RESP = KIKRESP(NOTFND)
               MOVE 'NOT RECORDED. PRESS ENTER AGAIN OR REPORT IT.'
                   TO WS-MSG
               PERFORM SEND-REQUEST
           ELSE IF WS-RESP NOT = KIKRESP(NORMAL)
               MOVE 'OUTCOME UNKNOWN. USE MENU OPTION 3 WITH THIS ID.'
                   TO WS-MSG
               PERFORM SEND-REQUEST
           ELSE IF PN-ACCT = WS-FROM AND PN-TO-ACCT = WS-TO
               AND PN-AMOUNT = WS-AMOUNT AND PN-TEXT = WS-TEXT
               MOVE 'ALREADY RECORDED BEFORE. NOT RECORDED AGAIN.'
                   TO WS-HEAD
               PERFORM SEND-RESULT
           ELSE
               MOVE 'NOT RECORDED: THIS ID HOLDS ANOTHER TRANSFER:'
                   TO WS-HEAD
               PERFORM SEND-RESULT.
       BUILD-RECORD.
           MOVE SPACES TO PEND-REC.
           MOVE WS-REQ-ID TO PN-ID.
           MOVE 'P' TO PN-STATUS.
           MOVE WS-FROM TO PN-ACCT.
           MOVE WS-TO TO PN-TO-ACCT.
           MOVE WS-AMOUNT TO PN-AMOUNT.
           MOVE WS-TEXT TO PN-TEXT.
           MOVE EIBUSRID TO PN-USER.
           MOVE EIBTRMID TO PN-TERM.
           MOVE ZERO TO PN-LAST-NO.
           EXEC KICKS ASKTIME ABSTIME(WS-ABSTIME) END-EXEC.
           EXEC KICKS FORMATTIME ABSTIME(WS-ABSTIME)
               YYYYMMDD(PN-SUB-DATE)
           END-EXEC.
           EXEC KICKS FORMATTIME ABSTIME(WS-ABSTIME)
               TIME(PN-SUB-TIME)
           END-EXEC.
      *
       SEND-REQUEST.
           MOVE LOW-VALUES TO OBMXFRO.
           MOVE WS-REQ-ID TO XREQO.
           IF WS-FROM NOT = SPACES MOVE WS-FROM TO XFROMO.
           IF WS-TO NOT = SPACES MOVE WS-TO TO XTOO.
           IF WS-AMT NOT = SPACES MOVE WS-AMT TO XAMTO.
           IF WS-TEXT NOT = SPACES MOVE WS-TEXT TO XTEXTO.
           MOVE WS-MSG TO XMSGO.
           EXEC KICKS SEND MAP('OBMXFR') MAPSET('OBSXFR')
               FROM(OBMXFRO) ERASE
           END-EXEC.
           MOVE 'D' TO CA-MODE.
       SHOW-RECORDED.
           PERFORM READ-REQUEST.
           IF WS-RESP NOT = KIKRESP(NORMAL) PERFORM NOT-AVAILABLE.
           MOVE 'THIS REQUEST IS RECORDED.' TO WS-HEAD.
           PERFORM SEND-RESULT.
       SEND-RESULT.
           MOVE LOW-VALUES TO OBMRESO.
           MOVE WS-HEAD TO RHEADO.
           MOVE PN-ID TO RREQO.
           MOVE PN-ACCT TO RFROMO.
           MOVE PN-TO-ACCT TO RTOO.
           MOVE PN-AMOUNT TO WS-MONEY.
           MOVE WS-MONEY TO RAMTO.
           MOVE PN-TEXT TO RTEXTO.
           MOVE PN-SUB-DATE TO WS-SUB-DATE.
           MOVE PN-SUB-TIME TO WS-SUB-TIME.
           MOVE PN-USER TO WS-SUB-USER.
           MOVE PN-TERM TO WS-SUB-TERM.
           MOVE WS-SUBMITTED TO RSUBMO.
           MOVE PN-BUS-DATE TO RBDAYO.
           PERFORM STATUS-TEXT.
           EXEC KICKS SEND MAP('OBMRES') MAPSET('OBSRES')
               FROM(OBMRESO) ERASE
           END-EXEC.
           MOVE 'R' TO CA-MODE.
       STATUS-TEXT.
           IF PN-STATUS = 'P'
               MOVE 'PENDING: NOT POSTED, BALANCES UNCHANGED' TO RSTATO
           ELSE IF PN-STATUS = 'E'
               MOVE 'IN BATCH: TAKEN BY THE BATCH, NOT YET CONFIRMED'
                   TO RSTATO
           ELSE IF PN-STATUS = 'A'
               MOVE 'POSTED: BALANCES INCLUDE IT' TO RSTATO
           ELSE
               MOVE 'REJECTED: NOT POSTED, BALANCES UNCHANGED' TO RSTATO
               PERFORM REASON-TEXT.
       REASON-TEXT.
           MOVE PN-REASON TO WR-CODE.
           IF PN-REASON = 'P01'
               MOVE 'AN ACCOUNT DOES NOT EXIST' TO WR-TEXT
           ELSE IF PN-REASON = 'P02'
               MOVE 'AN ACCOUNT IS NOT ACTIVE' TO WR-TEXT
           ELSE IF PN-REASON = 'P03'
               MOVE 'NOT ENOUGH FUNDS' TO WR-TEXT
           ELSE
               MOVE 'REFUSED BY BATCH VALIDATION' TO WR-TEXT.
           MOVE WS-REASON-LINE TO RREASO.
