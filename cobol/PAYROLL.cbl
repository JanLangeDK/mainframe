       IDENTIFICATION DIVISION.
       PROGRAM-ID. PAYROLL.
      *    SYNTHETIC PAYROLL DEMO: VALIDATE EMPLOYEES, COMPUTE ANNUAL
      *    SALARY (MONTHLY * 12) AND PENSION (7.5 PCT, ROUNDED HALF-UP).
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT EMP-FILE ASSIGN TO UT-S-EMPIN.
           SELECT RPT-FILE ASSIGN TO UT-S-RPTOUT.
       DATA DIVISION.
       FILE SECTION.
       FD  EMP-FILE
           LABEL RECORDS ARE OMITTED
           RECORD CONTAINS 80 CHARACTERS.
       01  EMP-REC COPY EMPREC.
       FD  RPT-FILE
           LABEL RECORDS ARE OMITTED
           RECORD CONTAINS 80 CHARACTERS.
       01  RPT-REC                 PIC X(80).
       WORKING-STORAGE SECTION.
       77  WS-EOF                  PIC X     VALUE 'N'.
       77  WS-REASON               PIC X(30) VALUE SPACES.
       77  WS-READ                 PIC S9(7) COMP-3 VALUE +0.
       77  WS-ACCEPTED             PIC S9(7) COMP-3 VALUE +0.
       77  WS-REJECTED             PIC S9(7) COMP-3 VALUE +0.
       77  WS-ANNUAL               PIC S9(7)V99 COMP-3 VALUE +0.
       77  WS-PENSION              PIC S9(6)V99 COMP-3 VALUE +0.
       77  WS-TOT-MONTHLY          PIC S9(11)V99 COMP-3 VALUE +0.
       77  WS-TOT-ANNUAL           PIC S9(11)V99 COMP-3 VALUE +0.
       77  WS-TOT-PENSION          PIC S9(11)V99 COMP-3 VALUE +0.
       77  WS-MAX-MONTHLY          PIC 9(7)V99 VALUE 99999.99.
       01  HDR-1.
           05  FILLER              PIC X(31)
               VALUE 'PAYROLL REPORT - SYNTHETIC DATA'.
           05  FILLER              PIC X(49) VALUE SPACES.
       01  HDR-2.
           05  FILLER              PIC X(40)
               VALUE 'EMP-ID  NAME                     MONTHLY'.
           05  FILLER              PIC X(40)
               VALUE '         ANNUAL      PENSION'.
       01  DTL-LINE.
           05  DTL-ID              PIC X(6).
           05  FILLER              PIC X(2)  VALUE SPACES.
           05  DTL-NAME            PIC X(20).
           05  FILLER              PIC X(3)  VALUE SPACES.
           05  DTL-MONTHLY         PIC ZZ,ZZ9.99.
           05  FILLER              PIC X(3)  VALUE SPACES.
           05  DTL-ANNUAL          PIC Z,ZZZ,ZZ9.99.
           05  FILLER              PIC X(3)  VALUE SPACES.
           05  DTL-PENSION         PIC ZZZ,ZZ9.99.
           05  FILLER              PIC X(12) VALUE SPACES.
       01  REJ-LINE.
           05  REJ-ID              PIC X(6).
           05  FILLER              PIC X(2)  VALUE SPACES.
           05  FILLER              PIC X(14) VALUE '*** REJECTED: '.
           05  REJ-REASON          PIC X(30).
           05  FILLER              PIC X(28) VALUE SPACES.
       01  CNT-LINE.
           05  CNT-LABEL           PIC X(20).
           05  CNT-VALUE           PIC Z,ZZZ,ZZ9.
           05  FILLER              PIC X(51) VALUE SPACES.
       01  AMT-LINE.
           05  AMT-LABEL           PIC X(20).
           05  AMT-VALUE           PIC ZZ,ZZZ,ZZZ,ZZ9.99.
           05  FILLER              PIC X(43) VALUE SPACES.
       01  END-LINE.
           05  FILLER              PIC X(13) VALUE 'END OF REPORT'.
           05  FILLER              PIC X(67) VALUE SPACES.
       PROCEDURE DIVISION.
       MAIN-PARA.
           OPEN INPUT EMP-FILE OUTPUT RPT-FILE.
           WRITE RPT-REC FROM HDR-1.
           WRITE RPT-REC FROM HDR-2.
           PERFORM READ-PARA.
           PERFORM PROCESS-PARA UNTIL WS-EOF = 'Y'.
           PERFORM TOTALS-PARA.
           CLOSE EMP-FILE RPT-FILE.
           STOP RUN.
       READ-PARA.
           READ EMP-FILE AT END MOVE 'Y' TO WS-EOF.
       PROCESS-PARA.
           ADD 1 TO WS-READ.
           PERFORM VALIDATE-PARA.
           IF WS-REASON = SPACES
               PERFORM ACCEPT-PARA
           ELSE
               PERFORM REJECT-PARA.
           PERFORM READ-PARA.
       VALIDATE-PARA.
           MOVE SPACES TO WS-REASON.
           IF EMP-ID NOT NUMERIC OR EMP-ID = '000000'
               MOVE 'INVALID EMPLOYEE ID' TO WS-REASON
           ELSE IF EMP-NAME = SPACES
               MOVE 'NAME MISSING' TO WS-REASON
           ELSE IF EMP-SALARY-X NOT NUMERIC
               MOVE 'SALARY NOT NUMERIC' TO WS-REASON
           ELSE IF EMP-SALARY = ZERO
               MOVE 'SALARY NOT POSITIVE' TO WS-REASON
           ELSE IF EMP-SALARY > WS-MAX-MONTHLY
               MOVE 'SALARY EXCEEDS LIMIT' TO WS-REASON.
       ACCEPT-PARA.
           COMPUTE WS-ANNUAL = EMP-SALARY * 12.
           COMPUTE WS-PENSION ROUNDED = WS-ANNUAL * 0.075.
           ADD 1 TO WS-ACCEPTED.
           ADD EMP-SALARY TO WS-TOT-MONTHLY.
           ADD WS-ANNUAL TO WS-TOT-ANNUAL.
           ADD WS-PENSION TO WS-TOT-PENSION.
           MOVE EMP-ID TO DTL-ID.
           MOVE EMP-NAME TO DTL-NAME.
           MOVE EMP-SALARY TO DTL-MONTHLY.
           MOVE WS-ANNUAL TO DTL-ANNUAL.
           MOVE WS-PENSION TO DTL-PENSION.
           WRITE RPT-REC FROM DTL-LINE.
       REJECT-PARA.
           ADD 1 TO WS-REJECTED.
           MOVE EMP-ID TO REJ-ID.
           MOVE WS-REASON TO REJ-REASON.
           WRITE RPT-REC FROM REJ-LINE.
       TOTALS-PARA.
           MOVE 'RECORDS READ' TO CNT-LABEL.
           MOVE WS-READ TO CNT-VALUE.
           WRITE RPT-REC FROM CNT-LINE.
           MOVE 'RECORDS ACCEPTED' TO CNT-LABEL.
           MOVE WS-ACCEPTED TO CNT-VALUE.
           WRITE RPT-REC FROM CNT-LINE.
           MOVE 'RECORDS REJECTED' TO CNT-LABEL.
           MOVE WS-REJECTED TO CNT-VALUE.
           WRITE RPT-REC FROM CNT-LINE.
           MOVE 'TOTAL MONTHLY' TO AMT-LABEL.
           MOVE WS-TOT-MONTHLY TO AMT-VALUE.
           WRITE RPT-REC FROM AMT-LINE.
           MOVE 'TOTAL ANNUAL' TO AMT-LABEL.
           MOVE WS-TOT-ANNUAL TO AMT-VALUE.
           WRITE RPT-REC FROM AMT-LINE.
           MOVE 'TOTAL PENSION' TO AMT-LABEL.
           MOVE WS-TOT-PENSION TO AMT-VALUE.
           WRITE RPT-REC FROM AMT-LINE.
           WRITE RPT-REC FROM END-LINE.
