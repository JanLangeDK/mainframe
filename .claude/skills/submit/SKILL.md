---
name: submit
description: Submit a JCL file to MVS via the ASCII card reader, wait for completion and report verified step return codes, abends and JCL errors.
argument-hint: "path/to/job.jcl"
---
1. Read the JCL. Refuse and ask the user if it deletes, scratches, initialises or overwrites datasets/volumes (IEHPROGM SCRATCH, IEHINITT, ICKDSF, DISP=(...,DELETE) on permanent datasets, IDCAMS DELETE).
2. Run `uv run scripts/submit.py $ARGUMENTS`. Job card must have MSGCLASS=A; JCL cards must end by col 71; at most one `SYSOUT=Z` DD (captured exactly as the report). The job is correlated by its JES2 number from `$HASP100`.
3. Report the per-step RCs from the output, abends, JCL errors and the evidence path. Exit 0 ok, 1 RC>4, 2 failure, 3 timeout, 4 unreachable.
