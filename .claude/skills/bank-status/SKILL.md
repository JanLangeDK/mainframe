---
name: bank-status
description: Show where the online bank stands - machine, last completed day, day in progress, online view, pending requests. Read-only.
---
Read-only. From the repository root:
1. `uv run scripts/status.py`. Not exit 0: report it and stop.
2. `uv run scripts/obank.py run OBLIST`: the first line is the control record (business date and state of the online view), then every request with its status.
3. `uv run scripts/datasets.py show HERC02.OBANK.SYSCTL`: last completed day (columns 1-8), day in progress (9-16, blank = none) and its stage (17-24).
Report these facts with the evidence path of the jobs. View closed or a day in progress: name the command of docs/online/DEMO.md, do not run it.
