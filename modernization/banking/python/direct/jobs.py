"""The banking JCL (banking/jcl/*.jcl) as step lists: same steps, programs, DD statements and COND logic."""
from programs import (bkcomit, bkctl, bkdump, bkexc, bkhlist, bkint, bkload, bkpost, bkracc, bkrec, bkrexp, bkstm,
                      bkval, bkvdup, bkvseq)
from system import DD, Step, iebgener, iefbr14, sort

B = "HERC02.BANK."


def card(text: str) -> DD:
    return DD(data=[text])


def sort_step(name: str, sortin, sortout: str, keys, lrecl: int, cond=False) -> Step:
    """SORT into an existing passed dataset; a temporary SORTIN is deleted (OLD,DELETE), a catalogued one kept."""
    temp = isinstance(sortin, str) and sortin.startswith("&&")
    return Step(name, lambda io: sort(io, keys), {
        "SORTIN": DD(sortin, "OLD" if temp else "SHR", "DELETE" if temp else "KEEP", lrecl=lrecl),
        "SORTOUT": DD(sortout, "OLD", "PASS", lrecl=lrecl)}, cond)


def empty(name: str, dsn: str, lrecl: int, normal="PASS", cond=False) -> Step:
    """IEBGENER from DD DUMMY: allocate an empty dataset."""
    return Step(name, iebgener, {"SYSUT1": DD(dummy=True, lrecl=lrecl), "SYSUT2": DD(dsn, "NEW", normal, lrecl=lrecl)},
                cond)


def ctl(name: str, function: str, date: str, cond=False, max_rc=0) -> Step:
    return Step(name, bkctl.main, {"CTLCARD": card(f"{function:<8}{date}"), "SYSCTL": DD(B + "SYSCTL", "OLD")}, cond,
                max_rc)


def repro(pairs):
    """IDCAMS REPRO between datasets (KSDS REPLACE: every key exists, so the records are replaced)."""
    def run(io):
        for src, dst in pairs:
            data = [r for x in io.cat.resolve(src) for r in io.cat.read(x, lrecl_of(src))]
            if dst in io.step.dds:
                for r in data:
                    io.write(dst, r)
                io.output(dst)
            else:
                io.cat.write(dst, data)
        return 0
    return run


def lrecl_of(dsn: str) -> int:
    return 200 if "CUST" in dsn else 120


def job_bkinit(date, sets, files):
    def define_gdgs(io):
        for name, limit in (("HIST", 40), ("ACCTBK", 5), ("CUSTBK", 5)):
            io.cat.gdg(B + name).write_text(str(limit))
        return 0
    return [Step("GDG", define_gdgs),
            Step("MODELS", iefbr14, {}, True),
            Step("SYSCTL", iebgener, {"SYSUT1": card("00000000"), "SYSUT2": DD(B + "SYSCTL", "NEW", "CATLG")}, True),
            empty("DAY0", B + "HIST(+1)", 80, "CATLG", True),
            empty("VALID", B + "WORK.VALID", 90, "CATLG", True),
            empty("VALREJ", B + "WORK.VALREJ", 90, "CATLG", True),
            empty("VALCTL", B + "WORK.VALCTL", 80, "CATLG", True)]


def job_bkloadm(date, sets, files):
    def define(io):
        io.cat.write(B + "ACCTMAST", io.input("ACCSEQ"))
        io.cat.write(B + "CUSTMAST", io.input("CUSSEQ"))
        return 0
    return [ctl("CHECK", "RELOAD", ""),
            Step("SRTACC", lambda io: sort(io, [(1, 10)]),
                 {"SORTIN": DD(data=files.get("ACCOUNTS", [])), "SORTOUT": DD("&&ACCIN", "NEW", "PASS")}, True),
            Step("SRTCUS", lambda io: sort(io, [(2, 8), (1, 1), (10, 1)]),
                 {"SORTIN": DD(data=files.get("CUSTOMERS", [])), "SORTOUT": DD("&&CUSIN", "NEW", "PASS")}, True),
            Step("LOAD", bkload.main, {"ACCTIN": DD("&&ACCIN", "OLD", "DELETE"),
                                       "CUSTIN": DD("&&CUSIN", "OLD", "DELETE"),
                                       "ACCTSEQ": DD("&&ACCSEQ", "NEW", "PASS", lrecl=120),
                                       "CUSTSEQ": DD("&&CUSSEQ", "NEW", "PASS", lrecl=200)}, True),
            Step("DEFINE", define, {"ACCSEQ": DD("&&ACCSEQ", "OLD", "DELETE", lrecl=120),
                                    "CUSSEQ": DD("&&CUSSEQ", "OLD", "DELETE", lrecl=200)}, True),
            dump_step(True)]


def dump_step(cond=False) -> Step:
    return Step("DUMP", bkdump.main, {"ACCTMAST": DD(B + "ACCTMAST", lrecl=120),
                                      "CUSTMAST": DD(B + "CUSTMAST", lrecl=200), "DUMPOUT": DD(sysout="Z")}, cond)


def job_bkval(date, sets, files):
    return [empty("INITW2", "&&W2", 90), empty("INITW4", "&&W4", 90),
            Step("SEQ", bkvseq.main, {"TRANIN": DD(data=files.get("TRANSACTIONS", [])),
                                      "WORKOUT": DD("&&W1", "NEW", "PASS", lrecl=90)}),
            sort_step("SORTID", "&&W1", "&&W2", [(1, 12), (81, 6)], 90, True),
            Step("DUP", bkvdup.main, {"WORKIN": DD("&&W2", "OLD", "DELETE", lrecl=90),
                                      "WORKOUT": DD("&&W3", "NEW", "PASS", lrecl=90)}, True),
            sort_step("SORTSEQ", "&&W3", "&&W4", [(81, 6)], 90, True),
            Step("VAL", bkval.main, {"BKDATE": card(date), "SYSCTL": DD(B + "SYSCTL"),
                                     "WORKIN": DD("&&W4", "OLD", "DELETE", lrecl=90),
                                     "VALID": DD(B + "WORK.VALID", "OLD", lrecl=90),
                                     "VALREJ": DD(B + "WORK.VALREJ", "OLD", lrecl=90),
                                     "CTL": DD(B + "WORK.VALCTL", "OLD"), "REPORT": DD(sysout="Z")}, True)]


def job_bkbkup(date, sets, files):
    return [Step("CHECK", bkctl.main, {"CTLCARD": card(f"BACKUP  {date}"), "SYSCTL": DD(B + "SYSCTL"),
                                       "VALCTL": DD(B + "WORK.VALCTL")}),
            Step("BACKUP", repro([(B + "ACCTMAST", "ACCTBK"), (B + "CUSTMAST", "CUSTBK")]),
                 {"ACCTBK": DD(B + "ACCTBK(+1)", "NEW", "CATLG", "DELETE", lrecl=120),
                  "CUSTBK": DD(B + "CUSTBK(+1)", "NEW", "CATLG", "DELETE", lrecl=200)}, True),
            ctl("OPEN", "OPEN", date, True)]


def job_bkpost(date, sets, files):
    clean = {n: DD(B + "WORK." + d, "MOD", "DELETE") for n, d in (("H", "HIST"), ("R", "POSTREJ"), ("C", "POSTCTL"))}
    return [ctl("CHECK", "POST", date),
            Step("CLEAN", iefbr14, clean, True),
            Step("POST", bkpost.main, {
                "BKDATE": card(date), "VALID": DD(B + "WORK.VALID", lrecl=90),
                "ACCTMAST": DD(B + "ACCTMAST", "OLD", lrecl=120),
                "HIST": DD(B + "WORK.HIST", "NEW", "CATLG", space=sets.get("HISTSPC", "(TRK,(30,30))")),
                "POSTREJ": DD(B + "WORK.POSTREJ", "NEW", "CATLG", lrecl=90),
                "CTL": DD(B + "WORK.POSTCTL", "NEW", "CATLG"), "REPORT": DD(sysout="Z")}, True),
            ctl("DONE", "POSTED", date, True, 4)]


def job_bkint(date, sets, files):
    return [ctl("CHECK", "INTEREST", date),
            Step("CLEAN", iefbr14, {"C": DD(B + "WORK.INTCTL", "MOD", "DELETE")}, True),
            Step("INT", bkint.main, {"BKDATE": card(date), "ACCTMAST": DD(B + "ACCTMAST", "OLD", lrecl=120),
                                     "HIST": DD(B + "WORK.HIST", "MOD"), "CTL": DD(B + "WORK.INTCTL", "NEW", "CATLG"),
                                     "REPORT": DD(sysout="Z")}, True),
            ctl("DONE", "INTDONE", date, True, 4)]


def job_bkrec(date, sets, files):
    return [ctl("CHECK", "RECON", date),
            Step("EXPECT", bkrexp.main, {"VALID": DD(B + "WORK.VALID", lrecl=90),
                                         "POSTREJ": DD(B + "WORK.POSTREJ", lrecl=90),
                                         "EXPECT": DD("&&EXP", "NEW", "PASS")}, True),
            empty("EMPTY", "&&EXPS", 80, cond=True), empty("EMPTY2", "&&HISTS", 80, cond=True),
            sort_step("SORTEXP", "&&EXP", "&&EXPS", [(1, 17)], 80, True),
            sort_step("SORTHIS", B + "WORK.HIST", "&&HISTS", [(9, 10), (19, 6), (77, 1)], 80, True),
            Step("DETAIL", bkracc.main, {"BKDATE": card(date), "ACCTBK": DD(B + "ACCTBK(0)", lrecl=120),
                                         "ACCTMAST": DD(B + "ACCTMAST", lrecl=120),
                                         "EXPECT": DD("&&EXPS", "OLD", "DELETE"), "HIST": DD("&&HISTS", "OLD", "DELETE"),
                                         "DETCTL": DD("&&DET", "NEW", "PASS")}, True),
            Step("REC", bkrec.main, {"BKDATE": card(date), "ACCTBK": DD(B + "ACCTBK(0)", lrecl=120),
                                     "ACCTMAST": DD(B + "ACCTMAST", lrecl=120), "HIST": DD(B + "WORK.HIST"),
                                     "VALCTL": DD(B + "WORK.VALCTL"), "POSTCTL": DD(B + "WORK.POSTCTL"),
                                     "INTCTL": DD(B + "WORK.INTCTL"), "DETCTL": DD("&&DET", "OLD", "DELETE"),
                                     "REPORT": DD(sysout="Z")}, True),
            ctl("DONE", "RECONOK", date, True)]


def job_bkstm(date, sets, files):
    return [ctl("CHECK", "STATEMNT", date),
            empty("INITW", "&&MONTH", 80, cond=True),
            sort_step("SORT", [B + "HIST", B + "WORK.HIST"], "&&MONTH", [(9, 10), (1, 8), (19, 6), (77, 1)], 80,
                      True),
            Step("STM", bkstm.main, {"BKDATE": card(date), "HIST": DD("&&MONTH", "OLD", "DELETE"),
                                     "ACCTMAST": DD(B + "ACCTMAST", "OLD", lrecl=120),
                                     "CUSTMAST": DD(B + "CUSTMAST", lrecl=200), "REPORT": DD(sysout="Z")}, True),
            ctl("DONE", "STMTDONE", date, True)]


def job_bkexc(date, sets, files):
    return [empty("INITW", "&&REJ", 90),
            sort_step("SORT", [B + "WORK.VALREJ", B + "WORK.POSTREJ"], "&&REJ", [(88, 3), (1, 12), (81, 6)], 90),
            Step("EXC", bkexc.main, {"BKDATE": card(date), "REJECTS": DD("&&REJ", "OLD", "DELETE", lrecl=90),
                                     "REPORT": DD(sysout="Z")}, True),
            ctl("DONE", "EXCEPTOK", date, True)]


def job_bkcomit(date, sets, files):
    return [ctl("CHECK", "COMMIT", date),
            Step("COMMIT", bkcomit.main, {"BKDATE": card(date), "WORKHIST": DD(B + "WORK.HIST"),
                                          "HIST": DD(B + "HIST(+1)", "NEW", "CATLG", "DELETE",
                                                     space=sets.get("COMTSPC", "(TRK,(30,30))")),
                                          "SYSCTL": DD(B + "SYSCTL", "OLD")}, True)]


def job_bkrest(date, sets, files):
    return [ctl("CHECK", "RESTART", date),
            Step("RESTORE", repro([(B + "ACCTBK(0)", B + "ACCTMAST"), (B + "CUSTBK(0)", B + "CUSTMAST")]), {}, True),
            ctl("REOPEN", "REOPEN", date, True)]


def job_bkdump(date, sets, files):
    return [dump_step()]


def job_bkhlist(date, sets, files):
    return [Step("LIST", bkhlist.main, {"HIST": DD(B + sets.get("HIST", "HIST(0)")), "LISTOUT": DD(sysout="Z")})]


def job_bkfixv(date, sets, files):
    """Test only: WORK.VALID becomes the one given transaction (card, sequence 000001, no duplicate mark, no reason)."""
    def fix(io):
        for r in io.input("SYSUT1"):
            io.write("SYSUT2", r + b"000001    ")
        return 0
    return [Step("FIX", fix, {"SYSUT1": DD(data=files["TRANSACTIONS"]), "SYSUT2": DD(B + "WORK.VALID", "OLD", lrecl=90)})]


JOBS = {"BKINIT": job_bkinit, "BKLOADM": job_bkloadm, "BKVAL": job_bkval, "BKBKUP": job_bkbkup,
        "BKPOST": job_bkpost, "BKINT": job_bkint, "BKREC": job_bkrec, "BKSTM": job_bkstm, "BKEXC": job_bkexc,
        "BKCOMIT": job_bkcomit, "BKREST": job_bkrest, "BKDUMP": job_bkdump, "BKHLIST": job_bkhlist,
        "BKFIXV": job_bkfixv}
