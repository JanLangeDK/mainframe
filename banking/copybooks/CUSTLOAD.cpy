       01  CUST-LOAD.
      *    CUSTOMER LOAD CARD (80 BYTES): 1 = NAME, 2 = ADDRESS
           05  CL-TYPE                 PIC X.
           05  CL-ID                   PIC X(8).
           05  CL-BODY                 PIC X(71).
           05  CL-NAME-CARD REDEFINES CL-BODY.
               10  CL-STATUS           PIC X.
               10  CL-NAME             PIC X(30).
               10  FILLER              PIC X(40).
           05  CL-ADDR-CARD REDEFINES CL-BODY.
               10  CL-LINE             PIC 9.
               10  CL-ADDR             PIC X(30).
               10  FILLER              PIC X(40).
