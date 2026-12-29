"""BKRRULE: reconciliation checks BR-R01..R03 on the totals dict (keys as in copybook RECTOT); sets R01..R03."""


def call(rt: dict) -> None:
    rt["R01"] = rt["R02"] = rt["R03"] = "P"
    expected = (rt["BAL-BEFORE"] + rt["HP-CREDITS"] + rt["HI-CREDITS"] - rt["HP-DEBITS"] - rt["HI-DEBITS"])
    if rt["BAL-AFTER"] != expected:
        rt["R01"] = "F"
    if rt["VAL-READ"] != rt["VAL-VALID"] + rt["VAL-REJECTED"]:
        rt["R02"] = "F"
    if rt["VAL-VALID"] != rt["POST-POSTED"] + rt["POST-REJECTED"]:
        rt["R02"] = "F"
    if rt["VAL-DATE"] != rt["DATE"] or rt["POST-DATE"] != rt["DATE"] or rt["INT-DATE"] != rt["DATE"]:
        rt["R03"] = "F"
    if (rt["POST-HISTORY"] != rt["HP-COUNT"] or rt["POST-CREDITS"] != rt["HP-CREDITS"]
            or rt["POST-DEBITS"] != rt["HP-DEBITS"]):
        rt["R03"] = "F"
    if (rt["INT-HISTORY"] != rt["HI-COUNT"] or rt["INT-CREDITS"] != rt["HI-CREDITS"]
            or rt["INT-DEBITS"] != rt["HI-DEBITS"]):
        rt["R03"] = "F"
