---
name: bank-demo
description: Prepare and accompany the banking demonstration of docs/online/PRESENTER.md. Resets the demonstration data after confirmation; user-invoked only.
argument-hint: "[rehearse]"
disable-model-invocation: true
---
With `rehearse`: `uv run scripts/staging.py run onlinetest.py demo` (a staging copy, not the user's data), report the checks, stop.
Otherwise:
1. `uv run scripts/status.py`. Down: suggest `/ipl`, stop.
2. `uv run scripts/obank.py run OBLIST`: tell the user how many requests exist. The reset deletes them and all business days of HERC02.OBANK.
3. Ask for confirmation of the reset. Only then: `uv run scripts/obank.py reset --confirm`. No: go on with the data as it is and say that amounts will differ.
4. Give the steps of docs/online/PRESENTER.md one by one; the user types them in c3270. Never ask for or show a password. The batch day is step 8.
