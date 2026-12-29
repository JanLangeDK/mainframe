"""BKPOST: post the valid transactions in input order to ACCTMAST; history, rejects, control totals, report."""
from decimal import Decimal

import records
from programs import bkpfee, bkprule
from programs.bkval import amount_line, count_line, line
from system import Ksds


class Post:
    def __init__(self, io):
        self.io = io
        self.bus_date = io.bus_date()
        self.wt, self.tr = records.new("WORKTRN"), records.new("TRANREC")
        self.main, self.to, self.hist = records.new("ACCTREC"), records.new("ACCTREC"), records.new("HISTREC")
        self.posted = self.rejected = self.history = self.fees = 0
        self.credits = self.debits = Decimal(0)
        self.move = Decimal(0)

    def run(self) -> int:
        io = self.io
        for dd in ("HIST", "POSTREJ", "CTL", "REPORT"):
            io.output(dd)
        self.mast = Ksds(io, "ACCTMAST", 1, 10, update=True)
        for rec in io.input("VALID"):
            self.post_one(rec)
        self.write_control()
        self.write_summary()
        return 0

    def post_one(self, rec: bytes) -> None:
        self.wt.buf[:] = rec
        self.tr.buf[:] = rec[:80]
        main_found, to_found = self.read_into(self.main, self.tr["TR-ACCT"]), "N"
        if self.tr["TR-TYPE"] == "XFR":
            to_found = self.read_into(self.to, self.tr["TR-TO-ACCT"])
        self.wt["WT-REASON"] = bkprule.call(self.tr["TR-TYPE"], self.tr["TR-AMOUNT"], main_found, self.main,
                                            to_found, self.to)
        if self.wt["WT-REASON"] == "   ":
            self.apply_transaction()
        else:
            self.rejected += 1
            self.io.write("POSTREJ", self.wt.bytes())

    def read_into(self, area, key: str) -> str:
        data = self.mast.read_key(key)
        if data is None:
            return "N"
        area.buf[:] = data
        return "Y"

    def apply_transaction(self) -> None:
        tr, main, hist = self.tr, self.main, self.hist
        self.posted += 1
        old_balance = main["AC-BALANCE"]
        hist["HI-LEG"] = "1"
        if tr["TR-TYPE"] == "DEP":
            self.move, hist["HI-TYPE"] = tr["TR-AMOUNT"], "DEP"
        else:
            self.move, hist["HI-TYPE"] = 0 - tr["TR-AMOUNT"], "WDL"
        if tr["TR-TYPE"] == "XFR":
            hist["HI-TYPE"] = "XFO"
        main["AC-BALANCE"] = main["AC-BALANCE"] + self.move
        main["AC-LAST-ACT"] = self.bus_date
        hist["HI-ACCT"], hist["HI-BALANCE"] = main["AC-NO"], main["AC-BALANCE"]
        self.write_history()
        if tr["TR-TYPE"] != "DEP":
            self.charge_fee(old_balance)
        self.mast.read_key(main["AC-NO"])  # REREAD-FOR-UPDATE
        self.mast.rewrite(main.bytes())
        if tr["TR-TYPE"] == "XFR":
            self.credit_to_account()

    def charge_fee(self, old_balance) -> None:
        fee = bkpfee.call(self.main, old_balance, self.bus_date)
        if fee > 0:
            self.fees += 1
            self.move = 0 - fee
            self.main["AC-BALANCE"] = self.main["AC-BALANCE"] + self.move
            self.main["AC-FEE-DATE"] = self.bus_date
            self.hist["HI-TYPE"], self.hist["HI-LEG"] = "FEE", "3"
            self.hist["HI-BALANCE"] = self.main["AC-BALANCE"]
            self.write_history()

    def credit_to_account(self) -> None:
        to, hist = self.to, self.hist
        self.move = self.tr["TR-AMOUNT"]
        to["AC-BALANCE"] = to["AC-BALANCE"] + self.move
        to["AC-LAST-ACT"] = self.bus_date
        hist["HI-TYPE"], hist["HI-LEG"] = "XFI", "2"
        hist["HI-ACCT"], hist["HI-BALANCE"] = to["AC-NO"], to["AC-BALANCE"]
        self.write_history()
        self.mast.read_key(to["AC-NO"])
        self.mast.rewrite(to.bytes())

    def write_history(self) -> None:
        hist = self.hist
        hist["HI-DATE"], hist["HI-SEQ"], hist["HI-AMOUNT"] = self.bus_date, self.wt["WT-SEQ"], self.move
        hist["HI-TRAN-ID"], hist["HI-TEXT"] = self.tr["TR-ID"], self.tr["TR-TEXT"]
        self.io.write("HIST", hist.bytes())
        self.history += 1
        if self.move > 0:
            self.credits += self.move
        else:
            self.debits -= self.move

    def write_control(self) -> None:
        ct = records.new("CTLREC")
        ct["CT-JOB"], ct["CT-DATE"] = "BKPOST", self.bus_date
        ct["CT-COUNT-1"], ct["CT-COUNT-2"], ct["CT-COUNT-3"], ct["CT-COUNT-4"] = (
            self.posted, self.rejected, self.history, self.fees)
        ct["CT-AMOUNT-1"], ct["CT-AMOUNT-2"] = self.credits, self.debits
        self.io.write("CTL", ct.bytes())

    def write_summary(self) -> None:
        w = self.io.write
        w("REPORT", line("BKPOST POSTING    BUSINESS DATE ", self.bus_date))
        for label, n in (("POSTED", self.posted), ("REJECTED", self.rejected), ("HISTORY RECORDS", self.history),
                         ("OVERDRAFT FEES", self.fees)):
            w("REPORT", count_line(label, n))
        w("REPORT", amount_line("CREDITS", self.credits))
        w("REPORT", amount_line("DEBITS", self.debits))


def main(io) -> int:
    return Post(io).run()
