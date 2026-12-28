---
name: spool
description: Browse collected job output and parsed results (steps, RCs, abends, diagnostics).
argument-hint: "list | show JOBNAME [--number N] | summary JOBNAME | printer JOBNAME"
---
Run `uv run scripts/spool.py $ARGUMENTS`. Output is saved under results/jobs/ by every submission. `printer` searches the live PRINTER1 file (prt/prt00e.txt) read-only.
