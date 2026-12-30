"""Phase E analysers: COBOL layouts, JCL dataset access, rule links, interpretation checks, freshness."""
import json
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))
from mflib import cobolscan, inventory, inventory_md, jclscan  # noqa: E402
import analyse  # noqa: E402

LIB = REPO / "banking" / "copybooks"


class CobolScanTest(unittest.TestCase):
    def test_elementary_sizes(self):
        for pic, usage, size in [("X(10)", "DISPLAY", 10), ("S9(11)V99", "COMP-3", 7), ("SV9(5)", "COMP-3", 3),
                                 ("9(4)", "COMP", 2), ("9(7)", "COMP", 4), ("-Z,ZZZ,ZZ9.99", "DISPLAY", 13),
                                 ("S9(7)V9(6)", "COMP-3", 7), ("ZZ9CR", "DISPLAY", 5)]:
            self.assertEqual(cobolscan.elementary_size(pic, usage), size, pic)

    def test_copybook_lengths_match_their_documentation(self):
        expected = {"ACCTREC": 120, "CUSTREC": 200, "WORKTRN": 90, "HISTREC": 80, "CTLREC": 80, "SYSCTL": 80,
                    "TRANREC": 80, "ACCTLOAD": 80, "CUSTLOAD": 80}
        for name, size in expected.items():
            self.assertEqual(cobolscan.scan_copybook(LIB / f"{name}.cpy")[0].size, size, name)

    def test_key_offset(self):
        rec = cobolscan.scan_copybook(LIB / "ACCTREC.cpy")[0]
        no = next(f for f in rec.walk() if f.name == "AC-NO")
        self.assertEqual((no.offset, no.size), (1, 10))  # the ISAM-interface key must not start at byte 0

    def test_fd_record_sizes_match_layouts(self):
        for path in sorted((REPO / "banking" / "cobol").glob("*.cbl")):
            p = cobolscan.scan_program(path, LIB)
            for rec in p.records.get("FILE", []):
                fd = p.fd_records.get(rec.name)
                if fd in p.fd_sizes:
                    self.assertEqual(rec.size, p.fd_sizes[fd], f"{path.name} {rec.name}")

    def test_period_inside_literal_does_not_end_sentence(self):
        text = "       PROCEDURE DIVISION.\n       P1.\n           DISPLAY 'A. B'.\n           STOP RUN.\n"
        self.assertEqual([s.words for s in cobolscan.sentences(text)][2], ["DISPLAY", "'A. B'"])


class JclScanTest(unittest.TestCase):
    def access(self, job, step):
        programs = {p.name: p for p in (cobolscan.scan_program(f, LIB) for f in (REPO / "banking" / "cobol").glob("*.cbl"))}
        s = next(x for x in jclscan.scan_job(REPO / "banking" / "jcl" / f"{job}.jcl").steps if x.name == step)
        return {(a["dsn"], a["generation"], a["access"]) for a in jclscan.access(s, programs.get(s.pgm))}

    def test_program_open_modes_decide_access(self):
        acc = self.access("BKPOST", "POST")
        self.assertIn(("HERC02.BANK.ACCTMAST", None, "update"), acc)
        self.assertIn(("HERC02.BANK.WORK.VALID", None, "read"), acc)
        self.assertIn(("HERC02.BANK.WORK.HIST", None, "create"), acc)

    def test_generations_and_utilities(self):
        self.assertIn(("HERC02.BANK.HIST", "+1", "create"), self.access("BKCOMIT", "COMMIT"))
        self.assertIn(("HERC02.BANK.ACCTBK", "0", "read"), self.access("BKREST", "RESTORE"))
        self.assertIn(("HERC02.BANK.WORK.HIST", None, "delete"), self.access("BKPOST", "CLEAN"))

    def test_open_output_on_disp_mod_is_an_append(self):
        self.assertIn(("HERC02.BANK.WORK.HIST", None, "append"), self.access("BKINT", "INT"))

    def test_open_inside_if_is_a_conditional_write(self):
        self.assertEqual(jclscan.open_access({"INPUT", "OUTPUT?"}), "read+conditional-write")
        self.assertEqual(jclscan.open_access({"INPUT", "OUTPUT"}), "read+write")

    def test_open_i_o_is_an_update(self):
        self.assertIn(("HERC02.BANK.SYSCTL", None, "update"), self.access("BKBKUP", "OPEN"))


class InventoryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = json.loads((analyse.OUT / "config.json").read_text())
        cls.data = inventory.build(cls.cfg)

    def decision(self, location):
        return next(d for d in self.data["rules"]["decisions"] if d["source"] == location)

    def test_reason_codes_link_rules_to_requirements(self):
        linked = {req for d in self.data["rules"]["decisions"] for req in d["requirements"]}
        self.assertEqual({f"BR-{c}" for c in ("V01", "V02", "V03", "V04", "V05", "V06", "V07", "V08", "P01", "P02",
                                               "P03")}, linked)
        self.assertEqual(self.decision("banking/cobol/BKPRULE.cbl:42")["requirements"], ["BR-P03"])

    def test_decisions_outside_rule_programs_are_captured(self):
        self.assertEqual(self.decision("banking/cobol/BKVDUP.cbl:35")["declared_requirements"], ["BR-V08"])
        self.assertEqual(self.decision("banking/cobol/BKSTM.cbl:146")["category"], "decision")
        self.assertEqual(self.decision("banking/cobol/BKCTL.cbl:61")["condition"], "CC-FUNCTION NOT = 'VALIDATE' AND CC-FUNCTION NOT = 'BACKUP' AND CC-FUNCTION NOT = 'COMMIT'")

    def test_sysctl_edges_from_the_backup_job(self):
        edges = {(e["from"], e["to"], e["when"]) for e in self.data["inventory"]["dataset_edges"]
                 if e["dsn"] == "HERC02.BANK.SYSCTL"}
        self.assertIn(("BKBKUP", "BKCOMIT", "same day"), edges)
        self.assertIn(("BKCOMIT", "BKVAL", "next day"), edges)

    def test_append_risk_is_raised(self):
        self.assertIn("banking/jcl/BKINT.jcl:24",
                      {x["source"] for x in self.data["risks"] if x["kind"] == "append-disp-mod"})

    def test_every_fact_has_a_source_location(self):
        for x in inventory_md.fact_sources(self.data):
            path, _, line = x.rpartition(":")
            self.assertTrue((REPO / path).exists() and int(line) <= len((REPO / path).read_text().splitlines()), x)

    def test_interpretations_must_point_at_facts(self):
        loc = "banking/cobol/BKPFEE.cbl:18"
        ok = {"id": "I99", "about": [f"{loc}#{inventory.line_stamp(loc)}"], "requirements": ["BR-P05"]}
        self.assertEqual(inventory_md.check_interpretations({"interpretations": [ok], "questions": []}, self.data), [])
        for bad in ({"about": ["banking/cobol/BKPFEE.cbl:1#0"]}, {"about": [f"{loc}#00000000"]},
                    {"requirements": ["BR-X99"]}):
            entry = {"interpretations": [ok | bad], "questions": []}
            self.assertTrue(inventory_md.check_interpretations(entry, self.data), bad)

    def test_nested_if_stays_inside_its_branch(self):
        """BKREC ADD-HISTORY: the inner IF HI-AMOUNT > ZERO ... ELSE belongs to the first branch; one outer ELSE."""
        source = "banking/cobol/BKREC.cbl"
        lines = (REPO / source).read_text().splitlines()
        first = self.decision(f"{source}:{next(i for i, text in enumerate(lines, 1) if 'IF HI-SEQ = 999999' in text)}")
        self.assertIn("IF HI-AMOUNT > ZERO", first["action"])
        self.assertIn("ELSE", first["action"])
        inner = [f"{source}:{i}" for i, text in enumerate(lines, 1) if "IF HI-AMOUNT > ZERO" in text]
        self.assertEqual(len(inner), 2)
        self.assertEqual([d for d in self.data["rules"]["decisions"] if d["source"] in inner], [])

    def test_only_pure_end_of_file_tests_are_control(self):
        self.assertEqual(self.decision("banking/cobol/BKSTM.cbl:129")["category"], "decision")  # BR-S01 selection
        self.assertTrue(inventory.is_control("WS-EOF = 'Y'", inventory.DEFAULTS))
        self.assertFalse(inventory.is_control("WS-EOF = 'N' AND AC-BALANCE NOT = ZERO", inventory.DEFAULTS))

    def test_every_requirement_is_traced(self):
        unlinked = [c["requirement"] for c in self.data["rules"].get("coverage", [])
                    if not (c["facts"] or c["comment_claims"] or c["interpretations"])]
        cov = inventory.coverage(self.data["rules"], json.loads((analyse.OUT / "interpretations.json").read_text()))
        self.assertEqual([c["requirement"] for c in cov if not (c["facts"] or c["comment_claims"]
                                                                  or c["interpretations"])], unlinked)
        self.assertEqual(unlinked, [])

    def test_stamp_covers_the_whole_sentence(self):
        self.assertEqual(inventory.line_stamp("banking/cobol/BKPFEE.cbl:18"),
                         inventory.line_stamp("banking/cobol/BKPFEE.cbl:19"))

    def test_committed_analysis_is_up_to_date(self):
        for name, text in analyse.render().items():
            self.assertEqual((analyse.OUT / name).read_text(), text, f"{name}: run uv run scripts/analyse.py")



class ParserEdgeTest(unittest.TestCase):
    def test_doubled_quote_stays_in_one_literal(self):
        text = "       PROCEDURE DIVISION.\n       P1.\n           DISPLAY 'IT''S'.\n"
        self.assertEqual(cobolscan.sentences(text)[2].words, ["DISPLAY", "'IT''S'"])

    def test_dd_data_ends_only_at_delimiter(self):
        jcl = "//J JOB\n//S EXEC PGM=X\n//IN DD DATA\n//NOT A STATEMENT\n/*\n//OUT DD SYSOUT=*\n"
        lines = [(op, operands) for _, _, op, operands in jclscan.statements(jcl)]
        self.assertIn(("DATA", "//NOT A STATEMENT"), lines)

    def test_member_is_not_a_generation(self):
        self.assertEqual(jclscan.dataset_base("A.LIB(MEM)"), ("A.LIB(MEM)", None))
        self.assertEqual(jclscan.dataset_base("A.HIST(-1)"), ("A.HIST", "-1"))


if __name__ == "__main__":
    unittest.main()
