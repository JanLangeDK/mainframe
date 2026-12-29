"""The mainframe collating sequence (EBCDIC): letters sort before digits."""


def key(text: str) -> bytes:
    return text.encode("cp037")
