---
name: ipl
description: Start Hercules and IPL MVS 3.8j (TK5) in a detached tmux session. Disruptive; user-invoked only.
disable-model-invocation: true
---
1. Run `uv run scripts/status.py --no-mvs`. If Hercules is already running, stop and report.
2. Run `uv run scripts/ipl.py` (waits up to 600s for "system initialization complete").
3. Run `uv run scripts/status.py` and report. Panel: `tmux attach -t mvs` (detach Ctrl-b d; never type quit). Then confirm `status.py` reports 0 non-loopback listeners.
On timeout do not retry or kill anything; report the last 30 lines of ~/mainframe/tk5/mvs-tk5/log/hardcopy.log.
