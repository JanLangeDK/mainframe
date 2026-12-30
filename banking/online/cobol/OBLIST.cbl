       IDENTIFICATION DIVISION.
       PROGRAM-ID. OBLIST.
      * READ-ONLY: LIST THE PENDING TRANSFER FILE, ONE LINE PER RECORD
      * (AUDIT TRAIL AND TEST EVIDENCE), CONTROL RECORD FIRST.
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT PEND-F ASSIGN TO DA-I-PENDING
               ACCESS IS SEQUENTIAL
               RECORD KEY IS PN-ID OF PEND-F-REC.
           SELECT LIST-OUT ASSIGN TO UT-S-LISTOUT.
       DATA DIVISION.
       FILE SECTION.
       FD  PEND-F   LABEL RECORDS ARE STANDARD
           RECORD CONTAINS 120 CHARACTERS.
       01  PEND-F-REC COPY PENDREC.
       FD  LIST-OUT LABEL RECORDS ARE OMITTED
           RECORD CONTAINS 132 CHARACTERS.
       01  LIST-REC                    PIC X(132).
       WORKING-STORAGE SECTION.
       01  PEND-REC COPY PENDREC.
       01  WS-EOF                      PIC X VALUE 'N'.
       01  LIST-LINE.
           05  LL-ID                   PIC X(12).
           05  FILLER                  PIC X VALUE SPACE.
           05  LL-STATUS               PIC X.
           05  FILLER                  PIC X VALUE SPACE.
           05  LL-ACCT                 PIC X(10).
           05  FILLER                  PIC X VALUE SPACE.
           05  LL-TO-ACCT              PIC X(10).
           05  FILLER                  PIC X VALUE SPACE.
           05  LL-AMOUNT               PIC 9(9).99.
           05  FILLER                  PIC X VALUE SPACE.
           05  LL-BUS-DATE             PIC X(8).
           05  FILLER                  PIC X VALUE SPACE.
           05  LL-REASON               PIC X(3).
           05  FILLER                  PIC X VALUE SPACE.
           05  LL-USER                 PIC X(8).
           05  FILLER                  PIC X VALUE SPACE.
           05  LL-TERM                 PIC X(4).
           05  FILLER                  PIC X VALUE SPACE.
           05  LL-SUB-DATE             PIC X(8).
           05  FILLER                  PIC X VALUE SPACE.
           05  LL-SUB-TIME             PIC X(6).
           05  FILLER                  PIC X VALUE SPACE.
           05  LL-TEXT                 PIC X(24).
           05  FILLER                  PIC X VALUE SPACE.
           05  LL-SUPV                 PIC X(8).
           05  FILLER                  PIC X VALUE SPACE.
           05  LL-TYPE                 PIC X(3).
           05  FILLER                  PIC X(2) VALUE SPACES.
       01  CONTROL-LINE.
           05  FILLER                  PIC X(20)
               VALUE 'LAST NUMBER ISSUED: '.
           05  CL-LAST-NO              PIC 9(10).
           05  FILLER                  PIC X(17)
               VALUE '  ONLINE VIEW OF '.
           05  CL-BUS-DATE             PIC X(8).
           05  CL-VIEW                 PIC X(9).
           05  FILLER                  PIC X(68) VALUE SPACES.
       PROCEDURE DIVISION.
       MAIN-LOGIC.
           OPEN INPUT PEND-F OUTPUT LIST-OUT.
           READ PEND-F INTO PEND-REC AT END MOVE 'Y' TO WS-EOF.
           PERFORM LIST-ONE UNTIL WS-EOF = 'Y'.
           CLOSE PEND-F LIST-OUT.
           STOP RUN.
       LIST-ONE.
           IF PN-STATUS OF PEND-REC = 'C'
               PERFORM LIST-CONTROL
           ELSE
               PERFORM LIST-TRANSFER.
           READ PEND-F INTO PEND-REC AT END MOVE 'Y' TO WS-EOF.
       LIST-CONTROL.
           MOVE PN-LAST-NO OF PEND-REC TO CL-LAST-NO.
           MOVE PN-BUS-DATE OF PEND-REC TO CL-BUS-DATE.
           MOVE ': OPEN' TO CL-VIEW.
           IF PN-REASON OF PEND-REC = 'UPD' MOVE ': CLOSED' TO CL-VIEW.
           WRITE LIST-REC FROM CONTROL-LINE.
       LIST-TRANSFER.
           MOVE PN-ID OF PEND-REC TO LL-ID.
           MOVE PN-STATUS OF PEND-REC TO LL-STATUS.
           MOVE PN-ACCT OF PEND-REC TO LL-ACCT.
           MOVE PN-TO-ACCT OF PEND-REC TO LL-TO-ACCT.
           MOVE PN-AMOUNT OF PEND-REC TO LL-AMOUNT.
           MOVE PN-BUS-DATE OF PEND-REC TO LL-BUS-DATE.
           MOVE PN-REASON OF PEND-REC TO LL-REASON.
           MOVE PN-USER OF PEND-REC TO LL-USER.
           MOVE PN-TERM OF PEND-REC TO LL-TERM.
           MOVE PN-SUB-DATE OF PEND-REC TO LL-SUB-DATE.
           MOVE PN-SUB-TIME OF PEND-REC TO LL-SUB-TIME.
           MOVE PN-TEXT OF PEND-REC TO LL-TEXT.
           MOVE PN-SUPV OF PEND-REC TO LL-SUPV.
           MOVE PN-TYPE OF PEND-REC TO LL-TYPE.
           IF LL-SUPV = '00000000' MOVE SPACES TO LL-SUPV.
           WRITE LIST-REC FROM LIST-LINE.
