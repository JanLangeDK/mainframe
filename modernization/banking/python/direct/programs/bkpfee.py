"""BKPFEE: overdraft fee BR-P05."""
from decimal import Decimal


def call(acct, old_balance, bus_date: str):
    if (acct["AC-TYPE"] == "C" and not old_balance < 0 and acct["AC-BALANCE"] < 0
            and acct["AC-FEE-DATE"] != bus_date):
        return Decimal("25.00")
    return Decimal(0)
