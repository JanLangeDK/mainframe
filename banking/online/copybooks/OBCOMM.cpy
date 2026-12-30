       01  OB-COMM.
      *    COMMAREA OF THE ONLINE BANKING PROGRAMS (80 BYTES)
           05  CA-MODE                 PIC X.
      *        N START THE SCREEN   D INPUT EXPECTED   R RESULT SHOWN
      *        A SHOW THE ACCOUNT IN CA-REQ-ID (OBCUS TO OBINQ)
           05  CA-REQ-ID               PIC X(12).
           05  CA-MSG                  PIC X(60).
           05  CA-TYPE                 PIC X(3).
      *        TYPE OF A NEW REQUEST, AS PN-TYPE (OBMENU TO OBXFR)
           05  FILLER                  PIC X(4).
