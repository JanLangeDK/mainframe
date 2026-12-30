       01  ACCS-REC.
      *    WHO MAY DO WHAT ONLINE (VSAM KSDS, 120 BYTES, KEY AZ-USER AT
      *    OFFSET 1). LOADED BY JOB OBACCES, READ BY OBAUTH ONLY.
           05  AZ-FLAG                 PIC X.
           05  AZ-USER                 PIC X(8).
           05  AZ-ROLE                 PIC X.
      *        T TELLER: THE ACCOUNTS BELOW, OWN REQUESTS
      *        S SUPERVISOR: EVERY ACCOUNT, EVERY REQUEST
           05  AZ-ACCT                 PIC X(10) OCCURS 5 TIMES.
           05  FILLER                  PIC X(60).
