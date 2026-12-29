---
name: analyse
description: Reverse-engineer legacy COBOL/JCL - inventories (programs, call graph, copybooks with byte layouts, jobs, dataset access, batch flow), business rules with file:line, risks; then interpretations and open questions kept apart from facts.
argument-hint: "[banking | cobol/PROG.cbl]"
---
Banking application (default):
1. Run `uv run scripts/analyse.py` (deterministic, no MVS). It writes analysis/banking/inventory.json, rules.json,
   risks.json and README.md - generated facts; never edit them by hand. `--check` exits 2 when they are stale.
2. Read analysis/banking/README.md and the JSON. Answer questions from the facts, citing their `source` (file:line).
3. Business meaning, requirement links not present in the code, and doubts go into
   analysis/banking/interpretations.json as `interpretations` (tag: AI interpretation) or `questions` (open
   question). Each entry's `about` lists fact source locations from the generated files; analyse.py refuses
   references that are not generated facts. Rerun analyse.py after editing.
4. Keep the three kinds distinct in every answer: fact (code), comment claim (source comment), interpretation.

Single program outside banking/ (e.g. cobol/PAYROLL.cbl): delegate to the modernization-engineer agent. Output
modernization/<program>/ANALYSIS.md: inputs/outputs with byte offsets; each business rule with source line refs;
PIC/COMP-3/ROUNDED/truncation semantics; dependency map (copybooks, DDNAMEs, JCL procs); compiler warnings; test gaps.
