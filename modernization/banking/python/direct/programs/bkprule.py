"""BKPRULE: posting checks BR-P01..P03 for both accounts before any update (BR-P04)."""


def call(tr_type: str, amount, main_found: str, main, to_found: str, to) -> str:
    if main_found != "Y":
        return "P01"
    if tr_type == "XFR" and to_found != "Y":
        return "P01"
    if main["AC-STATUS"] != "A":
        return "P02"
    if tr_type == "XFR" and to["AC-STATUS"] != "A":
        return "P02"
    if tr_type != "DEP":
        return check_funds(amount, main)
    return "   "


def check_funds(amount, main) -> str:
    if main["AC-TYPE"] == "S":
        available = main["AC-BALANCE"]
    else:
        available = main["AC-BALANCE"] + main["AC-OD-LIMIT"]
    return "P03" if amount > available else "   "
