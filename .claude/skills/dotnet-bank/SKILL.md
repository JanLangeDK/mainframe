---
name: dotnet-bank
description: Change or repair the .NET online bank (modernization/online) - where a rule belongs, how to build and test it offline. Use for any task on that program.
---
1. Read `modernization/online/README.md` and `CONTRACT.md`. The contract says what must hold for every use case.
2. Put a change where it belongs: financial rules in the batch library `modernization/banking/csharp/semantic`, use cases and rights in `App`, pages in `Web`. A layer knows only the one below; no packages.
3. A use case checks first and then saves everything in one step (`Change`, `keep`). Look for every place that lists the outcomes or statuses you add to.
4. Test, no MVS needed, one after the other:
   - `uv run scripts/equivalence.py --impl dotnet` (use cases), `uv run scripts/equivalence.py --impl web` (the same through the pages)
   - `uv run scripts/webtest.py` (the running program), `uv run python -m unittest tests.unit.test_dotnet_boundaries` (the layers)
5. These cases do not cover a new rule: add your own check for it. Report what you ran and what came out, and what you did not check.
