"""The relay between the box and a real model, and the checks of a discovery answer (scripts/discover.py). No model is called."""
import copy
import http.client
import json
import os
import socket
import sys
import tempfile
import time
import unittest
from getpass import getuser
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

import discover
from mflib import closedbox, evaluatorstore, findings, relay, scriptedmodel

KEY = "key-for-the-test"
GOOD = {"model": "claude-sonnet-5-6", "messages": [{"role": "user", "content": "go"}], "max_tokens": 1000, "tools": [{"name": "Read", "input_schema": {}}], "stream": True}


@unittest.skipIf(os.environ.get("MF_QA"), "the QA sandbox opens no ports")
class RelayTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.record, self.heads = Path(tmp.name), []
        self.model = scriptedmodel.ScriptedModel([lambda r: "fine"])
        handler = self.model.server.RequestHandlerClass
        inner = handler.do_POST
        handler.do_POST = lambda h: (self.heads.append(dict(h.headers)), inner(h))
        self.config = discover.settings()
        self.relay = relay.Relay(self.config, KEY, self.record, ["Read"], lambda: http.client.HTTPConnection("127.0.0.1", self.model.port, timeout=10))
        for server in (self.model, self.relay):
            server.__enter__()
            self.addCleanup(server.__exit__)

    def ask(self, body, path="/v1/messages?beta=true", method="POST") -> tuple[int, str]:
        connection = http.client.HTTPConnection("127.0.0.1", self.relay.port, timeout=10)
        connection.request(method, path, body if isinstance(body, bytes) else json.dumps(body), {"x-api-key": "from the box", "x-other": "1", "anthropic-version": "2023-06-01"})
        answer = connection.getresponse()
        return answer.status, answer.read().decode()

    def test_a_permitted_request_passes_with_the_key_of_the_relay(self):
        status, text = self.ask(GOOD)
        self.assertEqual((status, "fine" in text), (200, True))
        head = {k.lower(): v for k, v in self.heads[0].items()}
        self.assertEqual((head["x-api-key"], "x-other" in head), (KEY, False))
        self.assertNotIn(KEY, text + "".join(p.read_text() for p in self.record.iterdir()))

    def test_everything_else_is_refused_and_never_leaves(self):
        attempts = {"other model": GOOD | {"model": "claude-opus-5-6"}, "server tool": GOOD | {"tools": [{"type": "web_search_20260318", "name": "web_search"}]},
                    "a tool under the permitted name": GOOD | {"tools": [{"type": "web_fetch_20260318", "name": "Read"}]}, "more tools": GOOD | {"tools": GOOD["tools"] * 2}, "remote servers": GOOD | {"mcp_servers": []},
                    "other model as reserve": GOOD | {"fallbacks": "default"}, "long answer": GOOD | {"max_tokens": 32001}, "no limit": {k: v for k, v in GOOD.items() if k != "max_tokens"},
                    "name of the user": GOOD | {"system": f"home of {getuser()}"}, "no JSON": b"x", "no stream": GOOD | {"stream": False}}
        for name, body in attempts.items():
            with self.subTest(name):
                self.assertEqual(self.ask(body)[0], 400)
        for path in ("/v1/files", "/v1/messages/batches", "/v1/messages?x=1", "https://example.com/v1/messages"):
            self.assertEqual(self.ask(GOOD, path)[0], 400)
        self.assertEqual(self.ask(b"", method="GET")[0], 400)
        self.assertEqual((len(self.relay.refused), self.model.requests), (len(attempts) + 5, []))

    def test_money_and_time_limits(self):
        self.relay.spent = 4.995
        self.assertIn("money limit", self.ask(GOOD)[1])
        self.relay.spent, self.relay.deadline = 0, 0
        self.assertIn("time limit", self.ask(GOOD)[1])
        self.relay.deadline, self.relay.count = float("inf"), 60
        self.assertIn("turn limit", self.ask(GOOD)[1])
        self.assertEqual(self.model.requests, [])

    def test_an_answer_without_complete_usage_counts_with_the_estimate(self):
        whole = self.model.answer(GOOD)
        for name, answer in {"cut off": whole[:len(whole) // 2], "plain JSON": b'{"usage": {"output_tokens": 5}}', "error": b'{"type": "error"}'}.items():
            with self.subTest(name):
                self.relay.spent, self.model.answer = 0, lambda _, a=answer: a
                self.ask(GOOD)
                with self.relay.lock:
                    self.assertGreater(self.relay.spent, 0.01)  # 1000 tokens of output alone
        self.assertEqual(self.relay.estimated, 3)

    def test_a_rejected_request_costs_nothing(self):
        for status in (429, 529):
            with mock.patch.object(self.model.server.RequestHandlerClass, "do_POST", lambda h, s=status: h.send_error(s)):
                self.assertEqual(self.ask(GOOD)[0], status)
            with self.relay.lock:
                self.assertEqual((self.relay.spent, self.relay.estimated), (0, 0))

    def test_a_box_that_hangs_up_does_not_hide_the_cost(self):
        usage = {"type": "message_delta", "usage": {"output_tokens": 100000}}
        whole = self.model.answer(GOOD).decode().replace("event: message_stop", f"event: x\ndata: {json.dumps(usage)}\n\n" + ": filler\n" * 200000 + "event: message_stop").encode()
        self.model.answer = lambda _: whole
        body = json.dumps(GOOD).encode()
        with socket.create_connection(("127.0.0.1", self.relay.port)) as box:
            box.sendall(b"POST /v1/messages HTTP/1.1\r\nHost: x\r\nContent-Length: %d\r\n\r\n" % len(body) + body)
            box.recv(10)
        for _ in range(100):
            if self.relay.count and not self.relay.estimated:
                break
            time.sleep(0.05)
        self.assertAlmostEqual(self.relay.spent, 1.0)

    def test_cost(self):
        start = {"type": "message_start", "message": {"usage": {"input_tokens": 1000, "cache_read_input_tokens": 100000, "cache_creation_input_tokens": 3000, "cache_creation": {"ephemeral_1h_input_tokens": 1000}, "output_tokens": 1}}}
        end = {"type": "message_delta", "usage": {"output_tokens": 2000}}
        stop = {"type": "message_stop"}
        # 1000 x 2 + 2000 x 10 + 100000 x 0.1 + 1000 x 4 + 2000 x 2.5 = 41000 millionths
        self.assertAlmostEqual(self.relay.cost("".join(f"event: x\ndata: {json.dumps(e)}\n\n" for e in (start, end, stop))), 0.041)


class FindingsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        for name, _, _ in discover.CONTROL:
            (self.folder / name).parent.mkdir(parents=True, exist_ok=True)
            (self.folder / name).write_text("      *\n" * 16 + "           MOVE A TO B.\n" * 84)
        self.good = json.loads(discover.control_answer({}))

    def test_the_control_answer_is_right(self):
        self.assertEqual(findings.problems(findings.parse(f"```json\n{json.dumps(self.good)}\n```"), self.folder), [])

    def test_every_fault_is_noticed(self):
        def change(**values):
            def do(found):
                found["rules"][0] |= values
            return do
        source = {"file": discover.CONTROL[0][0], "from": 17, "to": 18}
        faults = {"no source": change(sources=[]), "unknown file": change(sources=[source | {"file": "docs/x"}]), "outside": change(sources=[source | {"file": "../x"}]), "past the end": change(sources=[source | {"to": 500}]),
                  "backwards": change(sources=[source | {"from": 19}]), "too much": change(sources=[source | {"to": 90}]), "only comments": change(sources=[source | {"from": 1, "to": 9}]), "text as line": change(sources=[source | {"from": "17"}]),
                  "certainty": change(certainty="sure"), "effect": change(effect="yes"), "dependency": change(depends_on=["R9"]), "same id": change(id="R2"), "wrong kind": change(fields=[]), "extra field": change(score=1),
                  "question without text": lambda f: f["questions"][0].pop("text"), "no questions": lambda f: f.pop("questions"), "empty": lambda f: f["rules"].clear()}
        for name, fault in faults.items():
            with self.subTest(name):
                found = copy.deepcopy(self.good)
                fault(found)
                self.assertNotEqual(findings.problems(found, self.folder), [])


class PaidRunTest(unittest.TestCase):
    def test_refused_when_the_approved_run_is_used(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(discover, "RUNS", Path(tmp)), mock.patch.object(discover, "session", side_effect=AssertionError("started")), \
                mock.patch.object(evaluatorstore, "problems", lambda: []), mock.patch.object(discover.legacyexport, "git", lambda *_: b""), mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": KEY}), mock.patch.object(relay, "model_known", lambda *_: False):
            self.assertEqual((discover.paid(), list(Path(tmp).iterdir())), (5, []))  # a bad key uses nothing up
            (Path(tmp) / "1").mkdir()
            (Path(tmp) / "1/report.json").write_text("{}")
            self.assertEqual(discover.paid(), 5)


@unittest.skipIf(os.environ.get("MF_QA"), "already inside the QA sandbox: it cannot be nested")
@unittest.skipUnless(Path(closedbox.SANDBOX).exists() and closedbox.CLAUDE.exists(), "needs macOS and Claude Code")
class WholeWayTest(unittest.TestCase):
    def test_control(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = discover.control(Path(tmp))
            self.assertEqual((report["status"], report["requests"], report["refused_by_relay"]), ("valid", 2, []))
            self.assertNotIn("control-key", "".join(p.read_text() for p in Path(tmp).iterdir()))
            record = discover.public_record(Path(tmp))
            self.assertEqual((record["session"]["tools"], len(record["tool_calls"]), len(record["requests"]), record["report"]["export_sha256"]), (["Read"], 2, 2, "private"))
            self.assertNotIn("PROCEDURE DIVISION", json.dumps(record))

    def test_a_forbidden_attempt_or_a_bad_answer_makes_the_run_invalid(self):
        for calls, answer in (([scriptedmodel.tool("Read", file_path="/etc/hosts")], discover.control_answer), ([scriptedmodel.tool("Read", file_path="INVENTORY.txt")], lambda r: "I found nothing.")):
            with tempfile.TemporaryDirectory() as tmp, scriptedmodel.ScriptedModel([calls, answer]) as model:
                self.assertEqual(discover.session(Path(tmp), (), KEY, lambda: http.client.HTTPConnection("127.0.0.1", model.port, timeout=60))["status"], "not valid")

    def test_a_stopped_session_is_recorded_as_such(self):
        slow = scriptedmodel.ScriptedModel([lambda r: time.sleep(8) or "late"])
        wanted = discover.settings()
        wanted["limits"]["minutes"] = 0.05
        with tempfile.TemporaryDirectory() as tmp, slow as model, mock.patch.object(discover, "settings", lambda: wanted):
            report = discover.session(Path(tmp), (), KEY, lambda: http.client.HTTPConnection("127.0.0.1", model.port, timeout=60))
            self.assertEqual((report["status"], report["answer"], json.loads((Path(tmp) / "report.json").read_text())), ("not valid", "none: time limit", report))


if __name__ == "__main__":
    unittest.main()
