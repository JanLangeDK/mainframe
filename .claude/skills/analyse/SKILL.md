---
name: analyse
description: Analyse a legacy COBOL program - record layouts, business rules, arithmetic semantics, validation order, dependencies (copybooks, DDs, procs) and risks.
argument-hint: "cobol/PROG.cbl"
---
Delegate to the modernization-engineer agent for $ARGUMENTS. Required output (write to modernization/<program>/ANALYSIS.md):
inputs/outputs with byte offsets; each business rule with source line refs; PIC/COMP-3/ROUNDED/truncation semantics; dependency map (copybooks, DDNAMEs, JCL procs); compiler warnings and their meaning; test coverage gaps.
