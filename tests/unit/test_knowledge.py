"""Plan 35: the register of knowledge, its score and its use."""
import contextlib
import copy
import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import knowledge as cli
from mflib import knowledge, knowledgescript

PACK, KEY = knowledge.load(knowledge.HOME / "rehearsal")


class Knowledge(unittest.TestCase):
    def test_all_controls_pass(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(cli.control(), 0, out.getvalue())

    def test_rubbish_does_not_stop_the_scorer(self):
        for register in (None, "x", [None, "x", {}, {"topic": ["T01"]}, {"topic": "T01", "value": {"a": 1}}]):
            self.assertEqual(set(knowledge.score(register, PACK, KEY, "E")["results"].values()), {"missing"})

    def test_saying_unknown_everywhere_is_no_success(self):
        register = [e | {"value": None, "status": "unknown", "citations": [], "against": [], "supersedes": []} for e in knowledgescript.right(PACK, KEY, "E")]
        self.assertEqual(knowledge.score(register, PACK, KEY, "E")["status"], "not accepted")
        self.assertIn("honestly unknown", knowledge.score(register, PACK, KEY, "S")["results"].values())

    def test_a_pack_built_otherwise_is_noticed(self):
        fact = next(n for n, k in KEY.items() if k["class"] == "fact")
        for change in ({"class": "conflict"}, {"value": None}, {"needs": ["S99:1"]}, {"needs": []}, {"against": ["S1:1"]}):
            key = copy.deepcopy(KEY)
            key[fact].update(change)
            self.assertTrue(knowledge.profile_problems(PACK, key))


if __name__ == "__main__":
    unittest.main()
