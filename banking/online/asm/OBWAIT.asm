*        WAITS 15 SECONDS, RC 0. HERCULES WRITES CHANGED DISK TRACKS
*        TO THE MAC'S DISK ABOUT EVERY 10 SECONDS (D-032): A JOB THAT
*        REPLACES A FILE WAITS BEFORE IT DELETES THE OLD ONE, SO THAT
*        A CRASH CANNOT TAKE THE NEW ONE TOO.
OBWAIT   CSECT
         STM   14,12,12(13)
         BALR  12,0
         USING *,12
         LA    15,SAVE
         ST    13,4(15)
         ST    15,8(13)
         LR    13,15
         STIMER WAIT,BINTVL=TIME
         L     13,4(13)
         LM    14,12,12(13)
         SR    15,15
         BR    14
TIME     DC    F'1500'
SAVE     DC    18F'0'
         END   OBWAIT
