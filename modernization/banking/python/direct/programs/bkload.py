"""BKLOAD: build master records from the sorted load cards; RC 12 when any card is rejected."""
import records


def after(a: str, b: str) -> bool:
    """a > b in the EBCDIC collating sequence (LOW-VALUES = '\x00' sorts first)."""
    return a.encode("cp037") > b.encode("cp037")


def main(io) -> int:
    accts, acct_errors = load_accounts(io)
    custs, cust_errors = load_customers(io)
    errors = acct_errors + cust_errors
    io.display(f"BKLOAD ACCOUNTS {accts:07d} CUSTOMERS {custs:07d} ERRORS {errors:05d}")
    return 12 if errors else 0


def load_accounts(io) -> tuple[int, int]:
    """(accounts written, cards rejected)."""
    al, ac = records.new("ACCTLOAD"), records.new("ACCTREC")
    io.output("ACCTSEQ")
    prev, count, errors = "\x00" * 10, 0, 0
    for card in io.input("ACCTIN"):
        al.buf[:] = card
        no = al["AL-NO"]
        if not after(no, prev):
            io.display(f"BKLOAD ACCOUNT OUT OF SEQUENCE {al['AL-NO']}")
            errors += 1
        elif any(al[f] is None for f in ("AL-BALANCE", "AL-OD-LIMIT", "AL-CR-RATE", "AL-OD-RATE", "AL-ACC-CR",
                                         "AL-ACC-DR")):
            io.display(f"BKLOAD ACCOUNT NOT NUMERIC {al['AL-NO']}")
            errors += 1
        else:
            build_account(al, ac)
            io.write("ACCTSEQ", ac.bytes())
            count += 1
        prev = no
    return count, errors


def build_account(al, ac) -> None:
    ac.spaces()
    for src, dst in (("AL-NO", "AC-NO"), ("AL-CUST-ID", "AC-CUST-ID"), ("AL-TYPE", "AC-TYPE"),
                     ("AL-STATUS", "AC-STATUS")):
        ac[dst] = al[src]
    ac["AC-BALANCE"] = 0 - al["AL-BALANCE"] if al["AL-BAL-SIGN"] == "-" else al["AL-BALANCE"]
    for src, dst in (("AL-OD-LIMIT", "AC-OD-LIMIT"), ("AL-CR-RATE", "AC-CR-RATE"), ("AL-OD-RATE", "AC-OD-RATE"),
                     ("AL-ACC-CR", "AC-ACC-CR"), ("AL-ACC-DR", "AC-ACC-DR")):
        ac[dst] = al[src]
    ac["AC-STMT-OPEN"] = ac["AC-BALANCE"]
    ac["AC-LAST-ACT"] = al["AL-LAST-ACT"]


def load_customers(io) -> tuple[int, int]:
    """(customers written, cards rejected)."""
    cl, cu = records.new("CUSTLOAD"), records.new("CUSTREC")
    io.output("CUSTSEQ")
    prev, have, count, errors = "\x00" * 8, False, 0, 0
    for card in io.input("CUSTIN"):
        cl.buf[:] = card
        if cl["CL-TYPE"] == "1":
            if have:
                io.write("CUSTSEQ", cu.bytes())
                count += 1
            if not after(cl["CL-ID"], prev):
                io.display(f"BKLOAD CUSTOMER OUT OF SEQUENCE {cl['CL-ID']}")
                errors += 1
            cu.spaces()
            cu["CU-ID"] = prev = cl["CL-ID"]
            cu["CU-STATUS"], cu["CU-NAME"] = cl["CL-STATUS"], cl["CL-NAME"]
            have = True
        elif cl["CL-TYPE"] == "2" and cl["CL-ID"] == prev and cl["CL-LINE"] in "123":
            cu[f"CU-ADDR-{cl['CL-LINE']}"] = cl["CL-ADDR"]
        else:
            io.display(f"BKLOAD BAD CUSTOMER CARD {cl['CL-TYPE']}{cl['CL-ID']}")
            errors += 1
    if have:
        io.write("CUSTSEQ", cu.bytes())
        count += 1
    return count, errors
