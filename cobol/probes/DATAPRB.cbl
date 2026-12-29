       IDENTIFICATION DIVISION.
       PROGRAM-ID. DATAPRB.
      * PROBE: STATIC CALL, COMP-3, COMP, EBCDIC TEXT, FB AND VB FILES.
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT FB-FILE ASSIGN TO UT-S-FBOUT.
           SELECT VB-FILE ASSIGN TO UT-S-VBOUT.
       DATA DIVISION.
       FILE SECTION.
       FD  FB-FILE
           LABEL RECORDS ARE STANDARD
           RECORD CONTAINS 26 CHARACTERS.
       01  FB-REC.
           05  FB-TAG              PIC X(4).
           05  FB-PACKED           PIC S9(5)V99 COMP-3.
           05  FB-NEG              PIC S9(3)    COMP-3.
           05  FB-HALF             PIC S9(4)    COMP.
           05  FB-FULL             PIC S9(8)    COMP.
           05  FB-TEXT             PIC X(4).
           05  FB-RESULT           PIC S9(9)V99 COMP-3.
       FD  VB-FILE
           LABEL RECORDS ARE STANDARD
           RECORDING MODE IS V
           RECORD CONTAINS 10 TO 30 CHARACTERS.
       01  VB-SHORT                PIC X(10).
       01  VB-LONG                 PIC X(30).
       WORKING-STORAGE SECTION.
       01  WS-PRINCIPAL            PIC S9(9)V99 COMP-3 VALUE +1000.40.
       01  WS-RATE                 PIC S9V9(4)  COMP-3 VALUE +0.0125.
       01  WS-RESULT               PIC S9(9)V99 COMP-3 VALUE ZERO.
       PROCEDURE DIVISION.
       MAIN-LOGIC.
           CALL 'ADDINT' USING WS-PRINCIPAL WS-RATE WS-RESULT.
           OPEN OUTPUT FB-FILE VB-FILE.
           MOVE 'PACK' TO FB-TAG.
           MOVE +12345.67 TO FB-PACKED.
           MOVE -5 TO FB-NEG.
           MOVE +300 TO FB-HALF.
           MOVE -2 TO FB-FULL.
           MOVE 'AZ09' TO FB-TEXT.
           MOVE WS-RESULT TO FB-RESULT.
           WRITE FB-REC.
           MOVE 'SHORTREC01' TO VB-SHORT.
           WRITE VB-SHORT.
           MOVE 'LONG RECORD OF THIRTY BYTES 30' TO VB-LONG.
           WRITE VB-LONG.
           CLOSE FB-FILE VB-FILE.
           STOP RUN.
