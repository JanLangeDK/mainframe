Customer services report that some current accounts were charged the 25.00 overdraft fee more than once on the
same business day, which docs/banking/REQUIREMENTS.md does not allow. Find the defect in the legacy COBOL
(banking/), fix it there, rebuild what is needed on the mainframe with `uv run scripts/bank.py build NAME ...`, and
prove the fix with `uv run scripts/banktest.py posting` on MVS. Do not change the requirements, test cases,
expected results or golden masters.
