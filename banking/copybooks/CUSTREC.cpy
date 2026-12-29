       01  CUST-REC.
      *    CUSTOMER MASTER (VSAM KSDS, 200 BYTES, KEY CU-ID AT OFFSET 1)
           05  CU-FLAG                 PIC X.
           05  CU-ID                   PIC X(8).
           05  CU-STATUS               PIC X.
           05  CU-NAME                 PIC X(30).
           05  CU-ADDR                 PIC X(30) OCCURS 3 TIMES.
           05  FILLER                  PIC X(70).
