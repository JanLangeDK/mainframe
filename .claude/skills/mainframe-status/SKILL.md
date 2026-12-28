---
name: mainframe-status
description: Show mainframe health - Hercules process, local ports, exposed listeners, MVS active jobs and TSO users.
---
Run `uv run scripts/status.py` from the repo root and summarise: Hercules up/down, port state, listener exposure warnings, MVS responsiveness, active TSO users. Exit 0 healthy, 1 MVS/console not responding, 2 a listener is bound to a non-loopback address (security regression - report it prominently), 4 Hercules down. Do not attempt fixes; suggest `/ipl` if down.
