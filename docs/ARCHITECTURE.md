# Architecture

```
Claude Code (agents + skills)            -- develops, explains, orchestrates
   │  invokes
scripts/*.py  (uv run, stdlib only)       -- executes, parses, validates
   │  127.0.0.1 only
   ├─ :3505 ASCII socket reader (00C) ──► JES2 ──► PRINTER1 (00E, class A) ──► prt/prt00e.txt ──► spool.find_job
   ├─ :8038 Hercules HTTP console ──► Hercules cmds and MVS '/' operator cmds (status, shutdown)
   └─ :3270 TN3270 via s3270 ──► VTAM/TSO (tso.py)
MVS: ~/mainframe/tk5/mvs-tk5 (never in git)   Evidence: results/ (git-ignored)
```

## Job lifecycle (verified)
1. `jobs.jobname/lint`: JOB card, MSGCLASS=A, JCL ≤ col 71.
2. Lock `results/.mainframe.lock` (serialises reader + printer use).
3. Record PRINTER1 size; send deck to :3505 (Hercules `sockdev ascii trunc eof`: one connection = one deck, EOF ends it).
4. Poll printer file from that offset for `****A START JOB n NAME` … `****A END JOB n NAME` separator pages.
5. Save `results/jobs/NAME-JOBnnnnn-ts.txt` + parsed `.json`.
6. `parse.py`: IEFACTRT step lines (`RC= nnnn` / `AB Sxxx`), IEF272I not executed, IEF452I/IEF453I JCL errors,
   IKFnnnnI-x compiler diagnostics, IKF9xxI runtime errors.

## COBOL build (compile.py / cobol.py)
Generated JCL: IEBUPDTE builds temporary `&&COPYLIB` from `copybooks/*.cpy` → `COBUCLG` (IKFCBL00 + IEWL + GO) with
`PARM.COB='LOAD,LIB,SUPMAP,...'`, instream source/data via `DD DATA,DLM=@@`, `GO.SYSOUT` + report DDs as `SYSOUT=*`.
No permanent datasets are created on MVS.

## Modules
`mflib/config` paths/ports · `lock` flock · `reader` card submit · `spool` printer job extraction · `parse` result parsing ·
`jobs` submit+wait+save · `cobol` JCL generation · `report` report extraction/diff · `console` HTTP console · `terminal` s3270 driver.
