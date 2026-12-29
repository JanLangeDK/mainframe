"""BKDUMP: print every account and customer master record."""
import records
from cobol import edit


def main(io) -> int:
    def w(text: str) -> None:
        io.write("DUMPOUT", text.encode("ascii"))

    io.output("DUMPOUT")
    a = records.new("ACCTREC")
    for rec in io.input("ACCTMAST"):
        a.buf[:] = rec
        w(" ".join([a["AC-NO"], a["AC-CUST-ID"], a["AC-TYPE"] + a["AC-STATUS"], edit(a["AC-BALANCE"], "+9(11).99"),
                    edit(a["AC-OD-LIMIT"], "9(7).99"), edit(a["AC-CR-RATE"], ".9(5)"), edit(a["AC-OD-RATE"], ".9(5)"),
                    a["AC-LAST-ACT"], a["AC-FEE-DATE"]]))
        w(" ".join([a["AC-NO"] + " ACR", edit(a["AC-ACC-CR"], "+9(9).9(6)"), edit(a["AC-ACC-DR"], "+9(9).9(6)"),
                    edit(a["AC-STMT-OPEN"], "+9(11).99")]))
    c = records.new("CUSTREC")
    for rec in io.input("CUSTMAST"):
        c.buf[:] = rec
        w(f"{c['CU-ID']} {c['CU-STATUS']} {c['CU-NAME']}")
        for i in (1, 2, 3):
            w(f"{c['CU-ID']}   {c[f'CU-ADDR-{i}']}")
    return 0
