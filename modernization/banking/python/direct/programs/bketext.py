"""BKETEXT: reason code -> reason text (table search)."""
TABLE = dict([("V01", "TRANSACTION ID BLANK"), ("V02", "WRONG OR INVALID DATE"), ("V03", "INVALID TYPE"),
         ("V04", "INVALID ACCOUNT"), ("V05", "INVALID TO-ACCOUNT"), ("V06", "INVALID AMOUNT"),
         ("V07", "INVALID CHANNEL OR LIMIT"), ("V08", "DUPLICATE TRANSACTION ID"), ("P01", "ACCOUNT NOT FOUND"),
         ("P02", "ACCOUNT NOT ACTIVE"), ("P03", "INSUFFICIENT FUNDS")])


def call(reason: str) -> str:
    return TABLE.get(reason, "UNKNOWN REASON").ljust(25)
