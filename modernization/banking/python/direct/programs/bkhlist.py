"""BKHLIST: list history records."""

import records
from cobol import edit


def main(io) -> int:
    hist = records.new("HISTREC")
    io.output("LISTOUT")
    for rec in io.input("HIST"):
        hist.buf[:] = rec
        io.write("LISTOUT", " ".join([
            hist["HI-DATE"], hist.raw("HI-SEQ"), hist["HI-LEG"], hist["HI-ACCT"], hist["HI-TYPE"],
            edit(hist["HI-AMOUNT"], "+9(9).99"), edit(hist["HI-BALANCE"], "+9(11).99"), hist["HI-TRAN-ID"],
            hist["HI-TEXT"]]).encode("ascii"))
    return 0
