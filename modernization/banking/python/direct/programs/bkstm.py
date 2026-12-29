"""BKSTM: month-end statements per account from the sorted month history; BR-S02 closing = master (RC 8)."""
from decimal import Decimal

import records
from cobol import edit
from system import Ksds, ebcdic


class Statements:
    def __init__(self, io):
        self.io = io
        self.month = io.bus_date()[:6]
        self.hist_records, self.hist_pos, self.hist_eof = io.input("HIST"), 0, False
        self.hist, self.acct, self.cust = records.new("HISTREC"), records.new("ACCTREC"), records.new("CUSTREC")
        self.statements, self.s02 = 0, "PASS"
        self.running = Decimal(0)

    def w(self, text: str) -> None:
        self.io.write("REPORT", text.encode("ascii"))

    def run(self) -> int:
        self.io.output("REPORT")
        self.w(f"BKSTM STATEMENTS  PERIOD {self.month}")
        self.cust_mast = Ksds(self.io, "CUSTMAST", 1, 8)
        mast = Ksds(self.io, "ACCTMAST", 1, 10, update=True)
        self.read_history()
        while (data := mast.read_next()) is not None:
            self.acct.buf[:] = data
            self.one_account(mast)
        self.w("STATEMENTS".ljust(20) + edit(Decimal(self.statements), "Z,ZZZ,ZZ9"))
        self.w("BR-S02 CLOSING = MASTER".ljust(30) + self.s02)
        return 8 if self.s02 == "FAIL" else 0

    def one_account(self, mast) -> None:
        no = self.acct["AC-NO"]
        while not self.hist_eof and before(self.hist["HI-ACCT"], no):
            self.read_history()
        self.running = self.acct["AC-STMT-OPEN"]
        if (not self.hist_eof and self.hist["HI-ACCT"] == no) or self.acct["AC-BALANCE"] != 0:
            self.write_statement()
        self.acct["AC-STMT-OPEN"] = self.running
        mast.rewrite(self.acct.bytes())

    def write_statement(self) -> None:
        self.statements += 1
        self.write_customer()
        self.w("OPENING BALANCE".ljust(74) + edit(self.running, "-Z,ZZZ,ZZZ,ZZ9.99"))
        while not self.hist_eof and self.hist["HI-ACCT"] == self.acct["AC-NO"]:
            self.write_move()
        self.w("CLOSING BALANCE".ljust(74) + edit(self.running, "-Z,ZZZ,ZZZ,ZZ9.99"))
        if self.running != self.acct["AC-BALANCE"]:
            self.s02 = "FAIL"
            self.w("*** BR-S02 CLOSING BALANCE DIFFERS FROM MASTER  " + edit(self.acct["AC-BALANCE"],
                                                                               "-Z,ZZZ,ZZZ,ZZ9.99"))
        self.w("")

    def write_customer(self) -> None:
        self.cust.spaces()
        data = self.cust_mast.read_key(self.acct["AC-CUST-ID"])
        if data is None:
            self.cust["CU-NAME"] = "*** CUSTOMER NOT FOUND"
        else:
            self.cust.buf[:] = data
        self.w(f"STATEMENT ACCOUNT {self.acct['AC-NO']} CUSTOMER {self.acct['AC-CUST-ID']}")
        for name in ("CU-NAME", "CU-ADDR-1", "CU-ADDR-2", "CU-ADDR-3"):
            self.w("    " + self.cust[name])

    def write_move(self) -> None:
        h = self.hist
        self.running += h["HI-AMOUNT"]
        self.w(" ".join([h["HI-DATE"], h.raw("HI-SEQ"), h["HI-TYPE"], h["HI-TRAN-ID"], h["HI-TEXT"],
                         edit(h["HI-AMOUNT"], "-ZZZ,ZZZ,ZZ9.99"), edit(self.running, "-Z,ZZZ,ZZZ,ZZ9.99")]))
        self.read_history()

    def read_history(self) -> None:
        """READ ... AT END; skip records of other months (GO TO READ-HISTORY)."""
        while True:
            if self.hist_pos >= len(self.hist_records):
                self.hist_eof = True
                return
            self.hist.buf[:] = self.hist_records[self.hist_pos]
            self.hist_pos += 1
            if self.hist["HI-DATE"][:6] == self.month:
                return


def before(a: str, b: str) -> bool:
    """a < b in the EBCDIC collating sequence."""
    return ebcdic(a.encode()) < ebcdic(b.encode())


def main(io) -> int:
    return Statements(io).run()
