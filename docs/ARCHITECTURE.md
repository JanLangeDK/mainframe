# Architecture

```
Claude Code (agents + skills)               -- develops, explains, orchestrates
   │ invokes
scripts/*.py  (uv run, stdlib only)          -- executes, parses, validates
   ├─ 127.0.0.1:3505 ASCII reader (00C) ─► JES2 ─┬─► PRINTER1 00E class A ─► prt/prt00e.txt  (job log, JCL, listings)
   │                                             └─► PRINTER2 00F class Z ─► prt/prt00f.txt  (the one report DD, exact)
   ├─ tmux session "mvs" (send-keys) ─► Hercules panel ─► log/hercules.log   (console: no network listener)
   ├─ log/hardcopy.log (MVS hardcopy) ─► $HASP100 → JES2 job number
   └─ 127.0.0.1:3270 TN3270 via s3270 ─► VTAM/TSO (tso.py; password from macOS Keychain)
MVS install: ~/mainframe/tk5/mvs-tk5 (never in git)      Evidence: results/ (git-ignored)
```

## Network posture (verified with lsof after restart)
All 31 Hercules listeners bound to 127.0.0.1 (TSO 3270, readers 3505/3506, 3705 NCP, 2703 RJE/TTY/2741).
HTTP console stopped; MVSDDT CTCTs removed; Hercules TCP/IP extension disabled (MVS FTPD/HTTPD cannot listen).
Config lives only in the TK5 local hooks: `local_conf/tk5.parm`, `local_conf/01`, `local_conf/tk5_lab.cnf`,
`local_scripts/SCR101A_lab` (DECISIONS D-006). `status.py` exits 2 if any listener is not loopback.

## Job lifecycle
1. `jobs.jobname/lint/report_dds`: JOB card, MSGCLASS=A, JCL ≤ col 71, ≤ 1 `SYSOUT=Z` DD.
2. Take `~/mainframe/.locks/mainframe.lock` (flock, shared by every checkout incl. evaluation sandboxes; serialises reader + printers; bounded wait; released on process death).
3. Record sizes of hardcopy, PRINTER1, PRINTER2 (a smaller file later = recreated by IPL → read from 0).
4. Send the deck to :3505 (`sockdev ascii trunc eof`: one connection = one deck).
5. Correlate: wait ≤ 60 s for `JOB n $HASP100 NAME ON READER1` → JES2 job number n. Else `JobTimeout` (reader/JES2).
6. Wait for `****A START/END JOB n NAME` on PRINTER1; then, if requested, `****Z START/END JOB n NAME` on PRINTER2.
   The report is the bytes between the START separator and the END separator page, form feeds removed.
7. Save `results/jobs/NAME-JOBnnnnn-ts.{txt,report.txt,json}`; `parse.py` extracts IEFACTRT step RCs/abends,
   IEF272I skipped steps, IEF452I/IEF453I JCL errors, IKFnnnnI-x diagnostics, IKF9xxI runtime errors.
Timeouts name the stage reached and the job number (`/$DJn` hint). Exit codes are shared (CLAUDE.md).

## COBOL build (compile.py / cobol.py)
IEBUPDTE → temporary `&&COPYLIB` from `copybooks/*.cpy` → `COBUCLG` (IKFCBL00, IEWL, GO) with `PARM.COB='LOAD,LIB,SUPMAP,…'`;
instream source/data via `DD DATA,DLM=@@` (every input line is a card, blank ones too); `GO.SYSOUT=*`; report DD `SYSOUT=Z`.
No permanent MVS datasets are created.

## Regression and comparison
`regress.py`: per case compile+run on MVS; PASS needs parser OK, exact report == expected.txt (line by line, trailing
blanks not observable), and no compiler diagnostic outside `allowed_warnings`. `compare.py`: modern output vs expected
and vs captured MVS report; volume run with CPU and elapsed reported separately for MVS GO step and Python.

## Blind experiments
Apart from both banks; picture, boxes and roles: [BLIND-MODERNIZATION.md](BLIND-MODERNIZATION.md), method: `evaluation/blind/README.md`.

## Modules
`mflib/config` paths · `lock` flock · `reader` cards · `spool` correlation + printer capture · `parse` results ·
`jobs` submit/wait/save · `cobol` JCL · `report` compare · `console` tmux+log · `terminal` s3270.
