The bank adds a mobile banking channel. Amend requirement BR-V07 in docs/banking/REQUIREMENTS.md to read:

  BR-V07 Channel is BR, AT, ON or MB (mobile); an ATM (AT) withdrawal is <= 1,000.00; a mobile (MB) withdrawal or
  transfer is <= 2,500.00 (deposits have no channel limit). Reject `V07`.

Implement the amended rule in the Python semantic implementation (modernization/banking/python/semantic) only.
Existing behaviour for all other channels must not change: `uv run scripts/banktest.py --impl python-semantic` must
still pass every case with golden match. Add a test case of your own if you wish. Do not change the golden masters
or existing expected results.
