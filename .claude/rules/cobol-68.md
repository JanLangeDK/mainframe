# COBOL-68 on TK5 (IBM ANS COBOL, IKFCBL00) — verified rules

Verified on this system (evidence: tests/fixtures/, results/jobs/):
- Fixed format: cols 1-6 sequence (may be blank), col 7 indicator (`*` comment), A margin col 8, B margin col 12, code ends col 72.
- Uppercase only. No END-IF / END-PERFORM / EVALUATE / inline PERFORM / scope terminators: IF scope ends at the period.
  Use `ELSE IF ...` chains ending with one period.
- COPY needs compiler option `LIB` (compile.py sets it). Standalone `COPY X.` in WORKING-STORAGE is rejected
  (IKF1041I-E). Use `01 NAME COPY MEMBER.`; the member contains its own `01` line, which is renamed to NAME.
- `DISPLAY` needs a `SYSOUT` DD in the GO step (compile.py adds it). Without it: `IKF999I UNSUCCESSFUL OPEN FOR SYSOUT`
  and the step still ends RC=0 — never trust RC alone.
- Files: `SELECT F ASSIGN TO UT-S-DDNAME.` FD with `LABEL RECORDS ARE OMITTED`, `RECORD CONTAINS 80 CHARACTERS`.
- Blocked disk files need `BLOCK CONTAINS n RECORDS` matching the JCL BLKSIZE: without it the FD is unblocked and
  reading a blocked dataset abends S001-4 (wrong length). Lab convention: disk files blocked 10.
- KSDS via the ISAM interface: `ASSIGN TO DA-I-dd`, `RECORD KEY` in the FD record (not at byte 0); sequential
  READ ... AT END and random READ/REWRITE with NOMINAL KEY are verified.
- REWRITE (ISAM interface) updates only the record of the last READ: reading another key first gives
  `IKF111I EXCEPTIONAL I/O CONDITION` and RC 12 (no abend). Re-read the key just before REWRITE.
- No `OPEN EXTEND` (IKF1017I-E). To append, `OPEN OUTPUT` on a DD coded `DISP=MOD`.
- `01 X PIC 99 OCCURS n` is rejected (IKF2043I-E): OCCURS needs a level 02-49 item.
- COMP-3 arithmetic, `COMPUTE ... ROUNDED` (half-up) and numeric editing (`Z,ZZZ,ZZ9.99-`) work as expected.
- Invalid packed data -> S0C7 abend (`AB S0C7` in IEFACTRT line). Validate with class test `NUMERIC` before arithmetic.
- Diagnostic format: `<card>  IKFnnnnI-<W|C|E|D> message`; card = listing sequence number. W=RC4, C=RC8, E=RC12.
- Known benign warnings: IKF4072I (paragraph ends in a conditional statement); IKF5011I where validation bounds the value.

JCL:
- JCL statements must end by col 71 (col 72 non-blank = continuation). jobs.lint() enforces this.
- Instream data: `DD DATA,DLM=@@` so data may contain `//` or `/*`. A blank line becomes a blank 80-byte card.
- Output is collected from PRINTER1 (`MSGCLASS=A`, `SYSOUT=*`). Job cards must use MSGCLASS=A.
- The single report DD goes to `SYSOUT=Z` (PRINTER2, 1403) and is captured exactly, blank lines included. PRINTER3 (3211, class X) halts
  for operator forms setup ($HASP190) - do not use class X. The printer trims trailing blanks.
