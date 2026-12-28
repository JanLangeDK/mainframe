---
name: datasets
description: Inspect MVS datasets read-only via batch jobs - list catalog entries for a level or print a dataset member.
argument-hint: "list LEVEL | show 'DSN(MEMBER)'"
---
Run `uv run scripts/datasets.py $ARGUMENTS` from the repo root.
- `list HERC01` -> IDCAMS LISTCAT LEVEL(HERC01) NAME
- `show 'SYS2.PROCLIB(COBUCLG)'` -> IEBGENER to SYSOUT
Report the result and the evidence file path. This skill never creates, changes or deletes datasets.
