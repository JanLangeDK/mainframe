//PRBCOND JOB (LAB),'COND CHAIN',CLASS=A,MSGCLASS=A,MSGLEVEL=(1,1)
//* Multi-step JCL: RC 8 and COND bypass; after an abend (S806, no such
//* program) a plain step is skipped and a COND=EVEN step still runs
//S1      EXEC PGM=IDCAMS
//SYSPRINT DD SYSOUT=*
//SYSIN    DD *
  SET MAXCC=8
/*
//S2      EXEC PGM=IEFBR14,COND=(4,LT)
//S3      EXEC PGM=IEFBR14,COND=(8,GT)
//S4      EXEC PGM=IEFBR14,COND=EVEN
//S5      EXEC PGM=NOSUCHPG
//S6      EXEC PGM=IEFBR14
//S7      EXEC PGM=IEFBR14,COND=EVEN
