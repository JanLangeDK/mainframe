---
name: bank-day
description: Run one business day of the online bank (extract, batch chain, publish) or restart a failed one. Changes balances; user-invoked only.
argument-hint: "YYYYMMDD [--restart]"
disable-model-invocation: true
---
1. Do what `/bank-status` does. Say which day is the last completed one and how many requests are pending.
2. Ask the user to confirm the date `$ARGUMENTS` and that all online sessions have ended. No date given: ask for it, do not choose one.
3. `uv run scripts/obank.py day $ARGUMENTS`
4. Exit 0: report the return codes and `uv run scripts/obank.py run OBLIST`. Otherwise quote the first job that was not OK and the row of docs/online/DEMO.md that fits.
   Exit 3 (timeout): never submit again; `uv run scripts/inflight.py`. A `--restart` is a new decision: ask first.
