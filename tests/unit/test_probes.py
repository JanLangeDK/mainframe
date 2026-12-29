"""Probe JCL embeds COBOL sources from cobol/probes/; the copies must not drift; expectations must parse."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class Probes(unittest.TestCase):
    def test_embedded_sources_match(self):
        jcl = "".join(p.read_text() for p in (ROOT / "jcl/probes").glob("*.jcl"))
        for src in (ROOT / "cobol/probes").glob("*.cbl"):
            self.assertIn(src.read_text(), jcl, src.name)

    def test_every_probe_has_jcl(self):
        expected = json.loads((ROOT / "tests/probes/expected.json").read_text())
        for name in (k for k in expected if not k.startswith("_")):
            self.assertTrue((ROOT / f"jcl/probes/{name}.jcl").exists(), name)


if __name__ == "__main__":
    unittest.main()
