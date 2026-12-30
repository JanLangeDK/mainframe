"""Branches of BKREXP and BKRACC that posting itself cannot produce (QA N1). Staging copy only; no golden master.

Run: uv run scripts/staging.py run ../tests/banking/detail/branches.py
One month-end day is posted correctly; then BKREC reads altered copies of its inputs (JCL overrides, nothing is changed). By hand:
seq 1 WDL 1,600.00 from 1001: 1,500.00 -> -100.00, fee -> -125.00; seq 2 DEP to the frozen 3001: P02; seq 3 WDL 9,000.00 from 1001: P03.
Interest: 1001 ODI 125.00 x 0.18 / 365 = 0.061644 -> 0.06; 1002 INT 1.71. WORK.HIST: WDL, FEE, ODI (1001), INT (1002).
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import bank  # noqa: E402
from mflib import chain, config, jobs  # noqa: E402

DAY, W = "20270131", "HERC02.BANK.WORK."
BASE = ROOT / "tests/banking/base"
HIST = f"//SORTIN   DD DSN={W}HIST,DISP=SHR"
BACKUP = "//ACCTBK   DD DSN=HERC02.BANK.ACCTBK(0),DISP=SHR"
VALID, REJECTS = f"//VALID    DD DSN={W}VALID,DISP=SHR", f"//POSTREJ  DD DSN={W}POSTREJ,DISP=SHR"


def card(n, kind, acct, cents, reason="   "):
    """80 columns; the text field carries reason (71-73) and sequence (75-80) for the 90-byte record."""
    return f"B{n:011d}{DAY}{kind}{acct:0>10}{'':10}{cents:011d}BR{'':14}{reason} {n:06d}"


def made(name, cards):
    """Step that writes work records (transaction, sequence, blank, reason) to a temporary dataset."""
    return "\n".join([f"//{name:<8} EXEC PGM=IEBGENER,COND=(0,NE)", "//SYSPRINT DD SYSOUT=*", "//SYSIN    DD *", "  GENERATE MAXFLDS=4",
                      "  RECORD FIELD=(80),FIELD=(6,75,,81),FIELD=(1,74,,87),FIELD=(3,71,,88)", "/*",
                      "//SYSUT1   DD *", *cards, "/*", f"//SYSUT2   DD DSN=&&{name},DISP=(NEW,PASS),UNIT=SYSDA,",
                      "//            SPACE=(TRK,(1,1)),DCB=(RECFM=FB,LRECL=90,BLKSIZE=900)", ""])


def part(name, source, length, limits):
    """Step that copies some records (IDCAMS SKIP, COUNT) to a temporary dataset."""
    return "\n".join([f"//{name:<8} EXEC PGM=IDCAMS,COND=(0,NE)", "//SYSPRINT DD SYSOUT=*", f"//IN       DD DSN={source},DISP=SHR",
                      f"//OUT      DD DSN=&&{name},DISP=(NEW,PASS),UNIT=SYSDA,", "//            SPACE=(TRK,(1,1)),",
                      f"//            DCB=(RECFM=FB,LRECL={length},BLKSIZE={length}0)", "//SYSIN    DD *",
                      f"  REPRO INFILE(IN) OUTFILE(OUT) {limits}", "/*", ""])


def from_parts(dd, *names):
    return "\n".join(f"//{dd if i == 0 else '':<8} DD DSN={n},DISP={'SHR' if '.' in n else '(OLD,DELETE)'}" for i, n in enumerate(names))


def reconcile(steps="", **swap):
    """BKREC with extra steps before EXPECT and some of its DD statements replaced."""
    text = chain.job_jcl("BKREC", {"DATE": DAY}).replace("//EXPECT  EXEC", steps + "//EXPECT  EXEC")
    for old, new in ((HIST, "hist"), (BACKUP, "backup"), (VALID, "valid"), (REJECTS, "rejects")):
        assert old in text
        text = text.replace(old, swap.get(new, old), 1)  # ACCTBK: DETAIL comes first; REC keeps the true totals
    return jobs.submit_and_wait(text, 180)


def with_reasons(second, third, cents=900000):
    """The three transactions with chosen reject reasons (and amount of the third)."""
    asked = [card(1, "WDL", "1001", 160000), card(2, "DEP", "3001", 500, second), card(3, "WDL", "1001", cents, third)]
    return dict(steps=made("ASKED", asked) + made("REJECTS", asked[1:]), valid=from_parts("VALID", "&&ASKED"),
                rejects=from_parts("POSTREJ", "&&REJECTS"))


H, POSTREJ = W + "HIST", W + "POSTREJ"
CASES = [  # what, BKREC inputs, lines expected after BR-R04
    ("nothing altered", {}, []),
    ("same, from cards", with_reasons("P02", "P03"), []),
    ("fee missing", dict(steps=part("H1", H, 80, "COUNT(1)") + part("H2", H, 80, "SKIP(2)"), hist=from_parts("SORTIN", "&&H1", "&&H2")),
     ["1", "MISSING 0000001001 000001 B00000000001"]),
    ("fee twice", dict(steps=part("H1", H, 80, "SKIP(1) COUNT(1)"), hist=from_parts("SORTIN", H, "&&H1")),
     ["1", "EXTRA 0000001001 000001 B00000000001"]),
    ("overdraft interest missing", dict(steps=part("H1", H, 80, "COUNT(2)") + part("H2", H, 80, "SKIP(3)"),
                                        hist=from_parts("SORTIN", "&&H1", "&&H2")), ["1", "MISSING 0000001001 999999 INTEREST"]),
    ("credit interest missing", dict(steps=part("H1", H, 80, "COUNT(3)"), hist=from_parts("SORTIN", "&&H1")),
     ["1", "MISSING 0000001002 999999 INTEREST"]),
    ("3001 not in the backup", dict(steps=part("B1", "HERC02.BANK.ACCTBK(0)", 120, "COUNT(3)"), backup=from_parts("ACCTBK", "&&B1")),
     ["R05 1 0000003001 0.00 1,000.00", "1", "REJECT 0000003001 000002 B00000000002"]),
    ("1001 not in the backup", dict(steps=part("B1", "HERC02.BANK.ACCTBK(0)", 120, "SKIP(1)"), backup=from_parts("ACCTBK", "&&B1")),
     # expected WDL and P03 reject for an unknown account (2), history WDL, FEE and ODI are extra (3)
     ["R05 1 0000001001 0.00 125.06-", "5", "MISSING 0000001001 000001 B00000000001"]),
    ("rejects twice", dict(rejects=from_parts("POSTREJ", POSTREJ, POSTREJ)), ["2", "REJECT 0000001001 000003 B00000000003"]),
    ("P03 with enough funds", with_reasons("P02", "P03", 900), ["1", "REJECT 0000001001 000003 B00000000003"]),
    ("P02 for an active account", with_reasons("P02", "P02"), ["1", "REJECT 0000001001 000003 B00000000003"]),
    ("P01 for an existing account", with_reasons("P01", "P03"), ["1", "REJECT 0000003001 000002 B00000000002"]),
    ("P03 for a deposit", with_reasons("P03", "P03"), ["1", "REJECT 0000003001 000002 B00000000002"]),
    ("no reason", with_reasons("   ", "P03"), ["1", "REJECT 0000003001 000002 B00000000002"]),
]


def found(report):
    """The BR-R05 and BR-R06 lines of the report in the short form of CASES."""
    lines, out = report.splitlines(), []
    for i, line in enumerate(lines):
        if line.startswith("BR-R05"):
            expected, balance = (lines[k][20:].strip() for k in (i + 3, i + 4))
            balance = balance.lstrip("- ") + "-" if balance.startswith("-") else balance
            out.append(f"R05 {lines[i + 1].split()[-1]} {lines[i + 2].split()[2]} {expected} {balance}")
        if line.startswith("BR-R06"):
            kind, _, acct, _, seq, _, tran = lines[i + 2].split()[1:]
            out += [lines[i + 1].split()[-1], f"{kind} {acct} {seq} {tran}"]
    return out


def main():
    assert not config.IS_NORMAL, "staging copy only"
    masters = {k: (BASE / f"{k.lower()}.txt").read_text().rstrip() for k in ("ACCOUNTS", "CUSTOMERS")}
    asked = "\n".join(card(n, k, a, c) for n, k, a, c in ((1, "WDL", "1001", 160000), (2, "DEP", "3001", 500), (3, "WDL", "1001", 900000)))
    assert bank.reset() == 0
    for job, values in (("BKINIT", {}), ("BKLOADM", masters), ("BKVAL", {"DATE": DAY, "TRANSACTIONS": asked}), ("BKBKUP", {"DATE": DAY}),
                        ("BKPOST", {"DATE": DAY}), ("BKINT", {"DATE": DAY})):
        assert jobs.exit_code(jobs.submit_and_wait(chain.job_jcl(job, values), 180)) == 0, job
    bad = 0
    for what, inputs, want in CASES:
        run = reconcile(**inputs)
        got = found(run.job.report or "")
        ok = got == want and run.result.max_rc == (8 if want else 0) and not run.result.abends
        bad += not ok
        print("PASS" if ok else "FAIL", f"{what:28}", "RC", run.result.max_rc, got if ok else f"{got} expected {want}", Path(run.output).name, flush=True)
    print(f"{len(CASES) - bad}/{len(CASES)} pass, commit {chain.git_head()}")
    return 2 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
