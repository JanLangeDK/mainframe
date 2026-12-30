       01  PEND-REC.
      *    ONLINE REQUEST (VSAM KSDS, 120 BYTES, KEY PN-ID AT
      *    OFFSET 1). ONE RECORD PER REQUEST, NEVER DELETED: OBARCH
      *    MOVES FINISHED ONES OF EARLIER DAYS TO THE ARCHIVE, PENDARC.
           05  PN-FLAG                 PIC X.
           05  PN-ID                   PIC X(12).
           05  PN-STATUS               PIC X.
      *        I ISSUED: ONLY A NUMBER AND ITS OWNER, PN-USER, WHEN
      *          THE VIEW SHOWED PN-BUS-DATE
      *        P PENDING (RECORDED ONLINE, NOT YET TAKEN BY A BATCH)
      *        E EXTRACTED INTO THE BUSINESS DAY PN-BUS-DATE
      *        A POSTED ON PN-BUS-DATE
      *        R REJECTED ON PN-BUS-DATE, RULE IN PN-REASON
      *        C CONTROL RECORD (KEY 000000000000): LAST NUMBER ISSUED;
      *          PN-REASON = UPD: RESULTS AND BALANCES OF PN-BUS-DATE
      *          ARE BEING UPDATED, NOTHING MAY BE SHOWN; ELSE ACCTONL
      *          HOLDS THE BALANCES AFTER PN-BUS-DATE (BLANK: START
      *          DATA)
           05  PN-ACCT                 PIC X(10).
           05  PN-TO-ACCT              PIC X(10).
           05  PN-AMOUNT               PIC 9(9)V99.
           05  PN-TEXT                 PIC X(24).
           05  PN-USER                 PIC X(8).
           05  PN-TERM                 PIC X(4).
           05  PN-SUB-DATE             PIC X(8).
           05  PN-SUB-TIME             PIC X(6).
           05  PN-BUS-DATE             PIC X(8).
           05  PN-REASON               PIC X(3).
           05  PN-LAST-NO              PIC 9(10).
           05  PN-SUPV REDEFINES PN-LAST-NO PIC X(10).
      *        CONTROL RECORD: LAST NUMBER. REQUEST: SUPERVISOR WHO
      *        RECORDED IT FOR ITS OWNER, ELSE ZEROS
           05  PN-TYPE                 PIC X(3).
      *        AS TR-TYPE: XFR TRANSFER, DEP DEPOSIT TO PN-ACCT, WDL
      *        WITHDRAWAL FROM PN-ACCT (PN-TO-ACCT IS BLANK FOR BOTH).
      *        SET WHEN THE NUMBER IS ISSUED. CONTROL RECORD: BLANK
           05  FILLER                  PIC X.
