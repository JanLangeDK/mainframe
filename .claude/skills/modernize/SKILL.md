---
name: modernize
description: Build an equivalent modern implementation of a COBOL program (Python, exact Decimal arithmetic) with identical inputs and byte-identical outputs.
argument-hint: "PROGRAM"
---
Delegate to the modernization-engineer agent for $ARGUMENTS. Implementation goes in modernization/<program>/ (never touch cobol/). It must reproduce the report exactly, then prove it with `/compare`. Finish with qa agent review.
