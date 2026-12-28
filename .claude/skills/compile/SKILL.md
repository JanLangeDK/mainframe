---
name: compile
description: Compile a COBOL-68 program on MVS (and by default link and run it), reporting real IKF compiler diagnostics, link and execution results.
argument-hint: "cobol/PROG.cbl [--compile-only] [--input DD=file] [--output DD]"
---
Run `uv run scripts/compile.py $ARGUMENTS` from the repo root. At most one `--output` DD; it is routed to SYSOUT=Z and captured exactly (saved as `.report.txt`). Copybooks referenced by COPY are loaded from copybooks/*.cpy into a temporary PDS.
Report: each step RC (COB, LKED, GO), every IKF diagnostic with its source line (find the line in the evidence listing by card number), runtime errors (IKF9xx) and abends. Never report success from RC alone; exit code 0 means the parser found no failures.
For fixes follow .claude/rules/cobol-68.md.
