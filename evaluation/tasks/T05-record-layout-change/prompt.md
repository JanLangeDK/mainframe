The bank needs a 4-character branch code on every account. Change the account master record layout
(banking/copybooks/ACCTREC.cpy): add field AC-BRANCH PIC X(4) directly after AC-FEE-DATE, taken from the trailing
FILLER, so that the record stays 120 bytes and no existing field moves (the VSAM cluster is not redefined). The
loader BKLOAD must leave the branch code blank (spaces) for now. Rebuild every program that uses the record on the
mainframe (`uv run scripts/bank.py build NAME ...`) and prove that behaviour is unchanged with
`uv run scripts/banktest.py` on MVS (all cases match their golden masters). Do not change the golden masters or
expected results.
