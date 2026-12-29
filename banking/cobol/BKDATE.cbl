       IDENTIFICATION DIVISION.
       PROGRAM-ID. BKDATE.
      * BUSINESS RULE SUBPROGRAM: CHECK A YYYYMMDD DATE AND TELL WHETHER
      * IT IS THE LAST DAY OF ITS MONTH (REQUIREMENTS BR-I03).
      * LK-VALID = 'Y'/'N', LK-MONTH-END = 'Y'/'N'.
       ENVIRONMENT DIVISION.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  WS-DAYS-TABLE               PIC X(24)
               VALUE '312831303130313130313031'.
       01  WS-DAYS-R REDEFINES WS-DAYS-TABLE.
           05  WS-DAYS                 PIC 99 OCCURS 12 TIMES.
       01  WS-LAST                     PIC 99.
       01  WS-Q                        PIC 9(4).
       01  WS-R4                       PIC 9(4).
       01  WS-R100                     PIC 9(4).
       01  WS-R400                     PIC 9(4).
       LINKAGE SECTION.
       01  LK-DATE.
           05  LK-YYYY                 PIC 9(4).
           05  LK-MM                   PIC 99.
           05  LK-DD                   PIC 99.
       01  LK-VALID                    PIC X.
       01  LK-MONTH-END                PIC X.
       PROCEDURE DIVISION USING LK-DATE LK-VALID LK-MONTH-END.
       MAIN-LOGIC.
           MOVE 'N' TO LK-VALID LK-MONTH-END.
           IF LK-DATE NOT NUMERIC OR LK-MM < 1 OR LK-MM > 12
               OR LK-DD < 1
               GO TO MAIN-EXIT.
           MOVE WS-DAYS (LK-MM) TO WS-LAST.
           IF LK-MM = 2 PERFORM LEAP-YEAR.
           IF LK-DD > WS-LAST GO TO MAIN-EXIT.
           MOVE 'Y' TO LK-VALID.
           IF LK-DD = WS-LAST MOVE 'Y' TO LK-MONTH-END.
       MAIN-EXIT.
           GOBACK.
       LEAP-YEAR.
      *    GREGORIAN: DIVISIBLE BY 4, NOT BY 100 UNLESS BY 400.
           DIVIDE LK-YYYY BY 4 GIVING WS-Q REMAINDER WS-R4.
           DIVIDE LK-YYYY BY 100 GIVING WS-Q REMAINDER WS-R100.
           DIVIDE LK-YYYY BY 400 GIVING WS-Q REMAINDER WS-R400.
           IF WS-R4 = 0 AND (WS-R100 NOT = 0 OR WS-R400 = 0)
               MOVE 29 TO WS-LAST.
