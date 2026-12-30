"""BKREXP: expected movements (BR-R06): merge the valid transactions with the posting rejects by sequence. Each valid
transaction is either rejected or has its legs. Reads neither history nor master."""
import records


class Expect:
    def __init__(self, io):
        self.io = io
        self.valid, self.rejects = iter(io.input("VALID")), iter(io.input("POSTREJ"))
        self.tr, self.ex = records.new("TRANREC"), records.new("EXPREC")

    def run(self) -> int:
        self.io.output("EXPECT")
        self.read_valid()
        self.read_reject()
        while self.wv or self.wr:
            self.match_one()
        return 0

    def match_one(self) -> None:
        if self.wr is None:
            self.posted_one()
        elif self.wv is None or self.wr["WT-SEQ"] < self.wv["WT-SEQ"]:
            self.stray_reject()
        elif self.wr["WT-SEQ"] > self.wv["WT-SEQ"]:
            self.posted_one()
        elif self.wr["WT-TRAN"] != self.wv["WT-TRAN"]:
            self.stray_reject()
        else:
            self.rejected_one()

    def posted_one(self) -> None:
        tr, ex = self.tr, self.ex
        tr.buf[:] = self.wv.bytes()[:80]
        ex["EX-SEQ"], ex["EX-REASON"], ex["EX-LEG"] = self.wv["WT-SEQ"], " ", "1"
        ex["EX-ACCT"] = tr["TR-ACCT"]
        ex["EX-TYPE"] = "XFO" if tr["TR-TYPE"] == "XFR" else tr["TR-TYPE"]
        self.write_main_leg()
        if tr["TR-TYPE"] == "XFR":
            ex["EX-LEG"], ex["EX-ACCT"], ex["EX-TYPE"], ex["EX-AMOUNT"] = "2", tr["TR-TO-ACCT"], "XFI", tr["TR-AMOUNT"]
            self.write_expected()
        self.read_valid()

    def rejected_one(self) -> None:
        self.write_reject("REJ", "1")
        self.read_valid()
        self.read_reject()

    def stray_reject(self) -> None:
        """Leg 0: sorts before a movement of the same account."""
        self.write_reject("ERR", "0")
        self.read_reject()

    def write_reject(self, kind: str, leg: str) -> None:
        tr, ex = self.tr, self.ex
        tr.buf[:] = self.wr.bytes()[:80]
        ex["EX-TYPE"], ex["EX-SEQ"], ex["EX-REASON"], ex["EX-LEG"] = kind, self.wr["WT-SEQ"], self.wr["WT-REASON"], leg
        ex["EX-ACCT"] = tr["TR-ACCT"]
        self.write_main_leg()

    def write_main_leg(self) -> None:
        tr, ex = self.tr, self.ex
        ex["EX-ALONE"] = "N" if tr["TR-TYPE"] == "XFR" else "Y"
        ex["EX-AMOUNT"] = tr["TR-AMOUNT"] if tr["TR-TYPE"] == "DEP" else 0 - tr["TR-AMOUNT"]
        self.write_expected()

    def write_expected(self) -> None:
        self.ex["EX-TRAN-ID"] = self.tr["TR-ID"]
        self.io.write("EXPECT", self.ex.bytes())

    def read_valid(self) -> None:
        rec = next(self.valid, None)
        self.wv = rec and records.new("WORKTRN", rec)

    def read_reject(self) -> None:
        rec = next(self.rejects, None)
        self.wr = rec and records.new("WORKTRN", rec)


def main(io) -> int:
    return Expect(io).run()
