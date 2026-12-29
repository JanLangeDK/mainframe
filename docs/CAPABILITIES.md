# Mainframe capabilities (verified on this TK5 system)

Each "verified" item comes from a probe job in `jcl/probes/`, checked against hand-written expectations in
`tests/probes/expected.json` by `uv run scripts/probe.py` (11/11 PASS twice in a row, jobs 170-191, 2026-12-29;
no HERC02.BANK leftovers on TSO001-003 afterwards, VTOC job 192). Checks match output lines from their start, so
source/JCL listing text (which starts with sequence numbers) cannot satisfy them.
Evidence: `results/jobs/PRB*` (generated, not in git). Unverified items are listed as such, not assumed.

## Languages and build
| Capability | Status | Evidence / facts |
|---|---|---|
| COBOL-68 (IKFCBL00) compile, link, run | verified | payroll suite; rules in `.claude/rules/cobol-68.md` |
| Copybooks | verified | `COPY` via IEBUPDTE `&&COPYLIB` (compile.py) |
| Separately compiled subprograms, static CALL | verified | probe `data`: two IKFCBL00 steps append to one `&&OBJ` (DISP=MOD), one IEWL link; main object first = entry point |
| Assembler XF (IFOX00) assemble/link/run | verified | probe `asm`: RC=7 returned, WTO on console. Errors listed as `IFOnnn` in the listing (not yet parsed by mflib) |
| Dynamic CALL (CALL identifier) | not tested | |

## JCL and job control
| Capability | Status | Evidence / facts |
|---|---|---|
| Multi-step jobs, COND, COND=EVEN | verified | probe `cond`: RC 8 bypasses COND=(4,LT), runs COND=(8,GT); after an S806 abend a plain step is flushed and a COND=EVEN step runs |
| Return codes, abends, diagnostics | verified | IEFACTRT RCs, `AB Sxxx/Uxxxx`, IKF diagnostics, IEF722I (bad password), IEF174I parsed |
| JES2 job monitoring | verified | job number from `$HASP100`; console `$DJn` (read-only) |
| Inter-job dependencies | not in JES2 3.8 | D-013: deterministic chain runner (to be built in Phase C) |
| Batch jobs under a named user | verified | `USER=HERC02` on the job card; password added at submit time from Keychain (D-015); probes assert no `DEFAULT PROD ACCOUNT`. One job per deck (only the first job card gets a password) |

## Datasets
| Capability | Status | Evidence / facts |
|---|---|---|
| Allocate / catalog / delete (IEFBR14) | verified | probe `hlq` as HERC02. Default user PROD is refused by RAKF (RAKF0005) |
| Sequential FB and VB records | verified | probe `data`: FB 26-byte record; VB records of 10 and 30 bytes |
| Partitioned (IEBUPDTE, IEBCOPY, IEBPTPCH) | verified | probe `utils` |
| Sequential copy (IEBGENER) | verified | probe `utils`: member to SYSOUT=Z, captured exactly |
| VSAM KSDS (IDCAMS DEFINE/REPRO/PRINT/DELETE) | verified | probe `vsam`. Must be `UNIQUE` on `TSO001`: SYS1.UCAT.TSO has no suballocation space (IDC3025I) |
| COBOL random READ / REWRITE / INVALID KEY on KSDS | verified | probe `ksds`, via the ISAM interface (`ASSIGN TO DA-I-dd`, NOMINAL KEY). ANS COBOL has no native VSAM syntax. ISAM rule: key may not start at byte 0 of an unblocked record (IKF2180I) -> keys start at offset 1 |
| COBOL sequential read of a KSDS | verified | BKDUMP (job 206) reads ACCTMAST and CUSTMAST in key order |
| COBOL random WRITE (insert) on KSDS | not tested | not needed in v1 (no account opening) |
| COBOL REWRITE after reading a different key | fails | IKF111I, RC 12, no abend (BKPOST job 224). REWRITE only the record of the last READ (BKPOST re-reads, job 229) |
| COBOL sequential READ + REWRITE on KSDS (OPEN I-O) | verified | BKINT, jobs 262/268 |
| GDG all-generations read (DSN = base name) | verified | BKSTM SORTIN: HIST base + WORK.HIST concatenated (statement case) |
| Out-of-space abend (secondary 0) | verified | SPACE=(TRK,(1,0)) on WORK.HIST: IEC031I D37-04, ABEND SD37 mid-posting (job 594) |
| SORT with zero input records | caveat | SORTOUT is never opened: a NEW SORTOUT has no end-of-file mark and the next reader abends S001-4 (job 252). Pre-write SORTOUT empty with IEBGENER from DUMMY, code DISP=OLD (job 257) |
| COBOL `OPEN EXTEND` | not supported | IKF1017I-E; append via `OPEN OUTPUT` + `DISP=MOD` |
| VSAM ESDS, RRDS, alternate indexes | not tested | |
| Generation data groups | verified | probe `gdg`: needs a model DSCB named like the base on TSO001; `(+1)`/`(+2)` within one job. `DELETE GDG FORCE` does NOT scratch generations: delete them by relative number (DISP=(OLD,DELETE)) first |
| SORT / MERGE (OS/360 Sort/Merge 1.06) | verified | probe `sort`: `SORTLIB DD DSN=SORT.MVS38.SORTLIB`; SORTWK allocated dynamically; MERGE needs SORTOUT DCB |

## Data representation
| Capability | Status | Evidence / facts |
|---|---|---|
| Packed decimal (COMP-3) | verified | +12345.67 -> `1234567C`; -5 -> `005D` (IDCAMS PRINT DUMP) |
| Binary (COMP) | verified | +300 halfword `012C`; -2 fullword `FFFFFFFE` |
| ROUNDED (half up) across a CALL | verified | 1000.40 x 0.0125 = 12.505 -> `00000001251C` |
| EBCDIC on MVS, ASCII on the Mac | verified | card reader 00C converts ASCII->EBCDIC (`AZ09` = `C1E9F0F9`, space `40`); printers convert back |
| Trailing blanks in printed reports | not observable | printer emulation trims them |

## Known system behaviour
- First `USER=` job after a job rejected with IEF722I (invalid password) fails with IEF174I; the next job runs
  normally (observed twice: jobs 97 and 103; cause inside MVS/RAKF not identified). Job 97 wrote an SVC dump that
  filled SYS1.DUMP (IEA994E); job 103 could not dump (IEA994A). Clearing dump datasets needs an operator command.
- Lab datasets: `HERC02.BANK.*` (catalog SYS1.UCAT.TSO) on the TSO user volumes: UNIT=SYSDA resolves to
  TSO001-TSO003; VSAM clusters and GDG model DSCBs on TSO001 (the catalog's volume). Approved 2026-12-29.
