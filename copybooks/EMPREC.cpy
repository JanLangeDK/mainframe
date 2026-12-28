       01  EMP-REC.
           05  EMP-ID              PIC X(6).
           05  EMP-NAME            PIC X(20).
           05  EMP-SALARY-X        PIC X(9).
           05  EMP-SALARY REDEFINES EMP-SALARY-X
                                   PIC 9(7)V99.
           05  FILLER              PIC X(45).
