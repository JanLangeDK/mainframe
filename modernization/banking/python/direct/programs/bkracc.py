"""BKRACC: detail checks of the reconciliation. For each account: start with the backup, apply the expected movements
(BKREXP), the fee (BKPFEE) and the interest (BKIRULE) in order. BR-R06: history holds exactly these movements. BR-R05:
the master holds the resulting balance and accruals. All inputs are in account order. Result: one record (DETCTL)."""
from decimal import Decimal

import records
from programs import bkdate, bkirule, bkpfee
from system import ebcdic

HIGH_VALUES = b"\xff" * 10


class Reader:
    """One input in account order: the current record and its key (HIGH-VALUES at end of file)."""

    def __init__(self, io, dd: str, copybook: str, key: str):
        self.records, self.copybook, self.key_field = iter(io.input(dd)), copybook, key
        self.read()

    def read(self) -> None:
        data = next(self.records, None)
        self.rec = records.new(self.copybook, data)
        self.key = HIGH_VALUES if data is None else ebcdic(self.rec[self.key_field].encode("ascii"))


class Detail:
    def __init__(self, io):
        self.io = io
        self.bus_date = io.bus_date()
        _, self.month_end = bkdate.call(self.bus_date)
        self.back = Reader(io, "ACCTBK", "ACCTREC", "AC-NO")     # from the backup, then as it should be
        self.mast = Reader(io, "ACCTMAST", "ACCTREC", "AC-NO")
        self.exp = Reader(io, "EXPECT", "EXPREC", "EX-ACCT")
        self.hist = Reader(io, "HIST", "HISTREC", "HI-ACCT")
        self.want = records.new("EXPREC")
        self.det = records.new("DETCTL")

    def run(self) -> int:
        det = self.det
        det["DT-DATE"], det["DT-R05"], det["DT-R06"] = self.bus_date, "P", "P"
        for name in ("DT-ACCTS", "DT-EXPECTED", "DT-FOUND", "DT-MOVES", "DT-MOVE-SEQ"):
            det[name] = 0
        while self.next_key() != HIGH_VALUES:
            self.one_account()
        self.io.write("DETCTL", det.bytes())
        return 0

    def next_key(self) -> bytes:
        self.key = min(r.key for r in (self.back, self.mast, self.exp, self.hist))
        return self.key

    def one_account(self) -> None:
        if self.back.key == self.key and self.mast.key == self.key:
            self.check_account()
        else:
            self.no_account()
        if self.back.key == self.key:
            self.back.read()
        if self.mast.key == self.key:
            self.mast.read()

    def no_account(self) -> None:
        """In one of backup and master only: an error. In neither: only rejects for an unknown account are right."""
        if self.back.key == self.key:
            self.account_error(self.back.rec["AC-NO"], self.back.rec["AC-BALANCE"])
        elif self.mast.key == self.key:
            self.account_error(self.mast.rec["AC-NO"], Decimal(0))
        while self.exp.key == self.key:
            self.unknown_expected()
        self.extra_movements()

    def unknown_expected(self) -> None:
        self.want.buf[:] = self.exp.rec.buf
        if self.want["EX-TYPE"] != "REJ" or self.want["EX-REASON"] != "P01":
            self.wanted_error("REJECT" if self.want["EX-TYPE"] in ("REJ", "ERR") else "MISSING")
        self.exp.read()

    def check_account(self) -> None:
        back, mast = self.back.rec, self.mast.rec
        while self.exp.key == self.key:
            self.check_expected()
        self.check_interest()
        self.extra_movements()
        if any(back[f] != mast[f] for f in ("AC-BALANCE", "AC-ACC-CR", "AC-ACC-DR")):
            self.account_error(back["AC-NO"], back["AC-BALANCE"])

    def check_expected(self) -> None:
        want = self.want
        want.buf[:] = self.exp.rec.buf
        if want["EX-TYPE"] in ("REJ", "ERR"):
            self.check_reject()
        else:
            old_balance = self.back.rec["AC-BALANCE"]
            self.match_wanted(allowed=self.back.rec["AC-STATUS"] == "A" and self.funds_available())
            if want["EX-AMOUNT"] < 0:
                self.check_fee(old_balance)
        self.exp.read()

    def check_reject(self) -> None:
        """P01 and P02 of a transfer may concern the other account: not checked. The account exists, so P01 of one
        account is wrong."""
        want, reason, alone = self.want, self.want["EX-REASON"], self.want["EX-ALONE"] == "Y"
        if (want["EX-TYPE"] == "ERR" or (reason == "P01" and alone)
                or (reason == "P02" and alone and self.back.rec["AC-STATUS"] == "A")
                or (reason == "P03" and self.funds_available()) or reason not in ("P01", "P02", "P03")):
            self.wanted_error("REJECT")

    def funds_available(self) -> bool:
        """BR-P03 for this account. A credit needs no funds."""
        back, amount = self.back.rec, self.want["EX-AMOUNT"]
        limit = back["AC-OD-LIMIT"] if back["AC-TYPE"] == "C" else 0
        return not amount < 0 or not back["AC-BALANCE"] + limit + amount < 0

    def check_fee(self, old_balance) -> None:
        fee = bkpfee.call(self.back.rec, old_balance, self.bus_date)
        if fee > 0:
            self.back.rec["AC-FEE-DATE"] = self.bus_date
            self.want["EX-LEG"], self.want["EX-TYPE"], self.want["EX-AMOUNT"] = "3", "FEE", 0 - fee
            self.match_wanted()

    def check_interest(self) -> None:
        back, want = self.back.rec, self.want
        old_balance = back["AC-BALANCE"]
        lk_int, lk_odi, _, _ = bkirule.call(back, self.month_end)
        back["AC-BALANCE"] = old_balance
        want["EX-ACCT"], want["EX-SEQ"], want["EX-TRAN-ID"] = back["AC-NO"], 999999, "INTEREST"
        if lk_int != 0:
            want["EX-LEG"], want["EX-TYPE"], want["EX-AMOUNT"] = "1", "INT", lk_int
            self.match_wanted()
        if lk_odi != 0:
            want["EX-LEG"], want["EX-TYPE"], want["EX-AMOUNT"] = "2", "ODI", 0 - lk_odi
            self.match_wanted()

    def match_wanted(self, allowed: bool = True) -> None:
        """Apply the movement to the expected balance and find it in the history; what stands before it there does not
        belong. Not allowed (BR-P02, BR-P03): an error of kind RULE; fee and interest are always allowed."""
        back, want = self.back.rec, self.want
        back["AC-BALANCE"] = back["AC-BALANCE"] + want["EX-AMOUNT"]
        place = (want["EX-SEQ"], want["EX-LEG"])
        while self.hist.key == self.key and self.hist_place() < place:
            self.extra_movement()
        if self.hist.key == self.key and self.hist_place() == place:
            self.compare_wanted(allowed)
            self.hist.read()
        else:
            self.wanted_error("MISSING")

    def hist_place(self) -> tuple:
        return self.hist.rec["HI-SEQ"], self.hist.rec["HI-LEG"]

    def compare_wanted(self, allowed: bool) -> None:
        hist, want = self.hist.rec, self.want
        if (hist["HI-DATE"] != self.bus_date or hist["HI-TYPE"] != want["EX-TYPE"]
                or hist["HI-AMOUNT"] != want["EX-AMOUNT"] or hist["HI-TRAN-ID"] != want["EX-TRAN-ID"]
                or hist["HI-BALANCE"] != self.back.rec["AC-BALANCE"]):
            self.wanted_error("DIFFERS")
        elif not allowed:
            self.wanted_error("RULE")

    def extra_movements(self) -> None:
        while self.hist.key == self.key:
            self.extra_movement()

    def extra_movement(self) -> None:
        hist = self.hist.rec
        self.movement_error("EXTRA", hist["HI-ACCT"], hist["HI-SEQ"], hist["HI-TRAN-ID"])
        self.hist.read()

    def wanted_error(self, kind: str) -> None:
        self.movement_error(kind, self.want["EX-ACCT"], self.want["EX-SEQ"], self.want["EX-TRAN-ID"])

    def movement_error(self, kind: str, acct: str, seq, tran_id: str) -> None:
        det = self.det
        if det["DT-R06"] == "P":
            det["DT-KIND"], det["DT-MOVE-ACCT"], det["DT-MOVE-SEQ"], det["DT-MOVE-ID"] = kind, acct, seq, tran_id
        det["DT-R06"] = "F"
        det["DT-MOVES"] = det["DT-MOVES"] + 1

    def account_error(self, acct: str, expected) -> None:
        """Expected balance; 0 found = not in the master."""
        det = self.det
        if det["DT-R05"] == "P":
            det["DT-ACCT"], det["DT-EXPECTED"] = acct, expected
            if self.mast.key == self.key:
                det["DT-FOUND"] = self.mast.rec["AC-BALANCE"]
        det["DT-R05"] = "F"
        det["DT-ACCTS"] = det["DT-ACCTS"] + 1


def main(io) -> int:
    return Detail(io).run()
