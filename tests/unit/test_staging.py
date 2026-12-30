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

    def test_environment_is_separate(self):
        env = staging.environment("a")
        self.assertNotEqual(env["MF_HOME"], str(config.MVS_HOME))
        self.assertNotEqual(env["MF_LOCK_DIR"], str(config.LOCK_DIR))
        self.assertNotEqual(env["MF_TMUX_SESSION"], config.TMUX_SESSION)
        self.assertEqual(env["MF_TSO_PORT"], "13270")


if __name__ == "__main__":
    unittest.main()
