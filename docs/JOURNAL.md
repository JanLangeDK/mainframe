# Journal

## 2026-12-28
- Discovery: Hercules pid running from terminal ttys000 (panel), MVS initialised 23:16, HERC01 logged on via c3270.
- 35 TCP listeners on `*`; HTTP console 8038 noauth; SHCMDOPT DISABLE (no host shell from console); macOS firewall off.
- Verified pipeline: 3505 reader → JES2 → PRINTER1 (00E, class A) → prt/prt00e.txt. PRINTER2=00F class Z, PRINTER3=002 class X.
- COBOL = IBM ANS COBOL-68 IKFCBL00; procs COBUC/COBUCG/COBUCL/COBUCLG/COBULG/COBUPC/COBUPCL in SYS2.PROCLIB.
- Probes: standalone COPY rejected (IKF1041I); COPY needs LIB; DISPLAY w/o SYSOUT → IKF999I with RC 0; S0C7 format captured.
- Bug found+fixed: generated JCL card 72 chars → IEF618I/IEF621I (col 72 = continuation). Added lint.
- PAYROLL compiled RC4 (3 justified warnings), report matched hand-derived expected output on first MVS run.
- Regression 5/5 PASS on MVS; mutation (wrong expected value) correctly FAILS with diff.
- Modern Python: 5/5 identical + 2,000 and 20,000-record differential runs byte-identical to MVS.
- Side effect: TSO logon probe for HERC02 disconnected at password prompt → `IKT108I ... WAITING FOR RECONNECT CUU0C1` (self-expiring).
