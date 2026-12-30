"""Offline tests of the staging copy: it may never share a port, lock or directory with the normal installation."""
import re
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))

import staging
from mflib import config


class StagingTest(unittest.TestCase):
    def test_every_port_moves(self):
        text = (REPO / "config/tk5-hardening/local_conf/tk5_lab.cnf").read_text()
        ports = re.findall(r"PORT:=(\d+)", text)
        moved = re.findall(r"PORT:=(\d+)", staging.move_ports(text, 10000))
        self.assertEqual(len(ports), 28)
        self.assertEqual([int(p) + 10000 for p in ports], [int(p) for p in moved])
        self.assertFalse(set(ports) & set(moved))

    def test_only_ports_change(self):
        line = "010C 3505 localhost:3506 sockdev ebcdic trunc eof"
        self.assertEqual(staging.move_ports(line, 10000), "010C 3505 localhost:13506 sockdev ebcdic trunc eof")

    def test_no_port_is_shared(self):
        text = "".join((REPO / "config/tk5-hardening/local_conf" / f).read_text() for f in ("tk5_lab.cnf", "tk5.parm"))
        normal = {int(p) for p in re.findall(r"(?:PORT:=|127\.0\.0\.1:|localhost:)(\d+)", text)} | config.NORMAL_PORTS
        every = [p + shift for shift in (0, *staging.SHIFT.values()) for p in normal]
        self.assertEqual(len(every), len(set(every)))
        self.assertLess(max(every), 49152)

    def test_environment_is_separate(self):
        environments = [staging.environment(name) for name in staging.SHIFT]
        for key in environments[0].keys() - {"MF_BACKUPS"}:
            self.assertEqual(len({env[key] for env in environments}), 3, key)
        for env in environments:
            self.assertNotEqual(env["MF_HOME"], str(config.MVS_HOME))
            self.assertFalse(config.NORMAL_PORTS & {int(env[k]) for k in env if k.endswith("_PORT")})


if __name__ == "__main__":
    unittest.main()
