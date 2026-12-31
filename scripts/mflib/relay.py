"""The only way from the box to a real model: a local relay outside the box that holds the key and passes on nothing but permitted model requests.

It refuses other paths, models, tools and fields, anything that names the user or this repository, and every request that could exceed the money or time
limit. Requests and answers are recorded in a private folder; the key is in no record.
"""
import http.client
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import blindprobe

UPSTREAM = "api.anthropic.com"
PATHS = ("/v1/messages", "/v1/messages?beta=true")
FIELDS = {"model", "messages", "system", "tools", "metadata", "max_tokens", "thinking", "context_management", "output_config", "stream"}
PASSED = ("anthropic-version", "anthropic-beta", "content-type")
BYTES_PER_TOKEN = 2  # fewer than any text here has, so the estimate before a request is too high rather than too low


def anthropic() -> http.client.HTTPSConnection:
    return http.client.HTTPSConnection(UPSTREAM, timeout=600)


def model_known(key: str, model: str) -> bool:
    """A free question that sends nothing of the source: does the provider accept this key for this model?"""
    connection = http.client.HTTPSConnection(UPSTREAM, timeout=30)
    connection.request("GET", f"/v1/models/{model}", headers={"x-api-key": key, "anthropic-version": "2023-06-01"})
    return connection.getresponse().status == 200


class Quiet(ThreadingHTTPServer):
    def handle_error(self, *_):
        """No traceback: it could show a header with the key."""


class Relay:
    def __init__(self, config: dict, key: str, record: Path, tools: list[str], upstream=anthropic):
        self.config, self.key, self.record, self.tools, self.upstream = config, key, record, tools, upstream
        self.spent, self.refused, self.count, self.lock = 0.0, [], 0, threading.Lock()  # `spent` includes the estimate of every answer without a complete usage
        self.estimated = 0
        self.deadline = time.monotonic() + config["limits"]["minutes"] * 60
        relay = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                relay.handle(self)

            def do_GET(self):
                relay.refuse(self, f"method GET {self.path}")

            do_HEAD = do_PUT = do_DELETE = do_CONNECT = do_GET

            def log_message(self, *_):
                pass

        self.server = Quiet(("127.0.0.1", 0), Handler)
        self.port = self.server.server_address[1]

    def __enter__(self):
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        return self

    def __exit__(self, *_):
        self.server.shutdown()
        self.server.server_close()

    def objection(self, path: str, body: bytes) -> str:
        """Why this request may not go out, or nothing."""
        try:
            request = json.loads(body)
        except ValueError:
            return "no JSON"
        if path not in PATHS:
            return f"path {path}"
        if request.get("model") != self.config["model"]:
            return f"model {request.get('model')}"
        if extra := request.keys() - FIELDS:
            return f"fields {sorted(extra)}"
        if [t.get("name") for t in request.get("tools", [])] not in ([], self.tools) or any(t.get("type", "custom") != "custom" for t in request.get("tools", [])):
            return "tools"
        if told := blindprobe.told([request]):
            return told[0]
        if request.get("stream") is not True:
            return "no stream"
        if time.monotonic() > self.deadline:
            return "time limit"
        if self.count >= self.config["limits"]["turns"]:
            return "turn limit"
        limits = self.config["limits"]
        if request.get("max_tokens", 1 << 30) > limits["output_tokens_per_answer"]:
            return "max_tokens"
        return "money limit" if self.spent + self.most(body) > limits["usd"] else ""

    def most(self, body: bytes) -> float:
        price = self.config["price_per_million"]
        return (len(body) / BYTES_PER_TOKEN * price["cache_write_1h"] + json.loads(body)["max_tokens"] * price["output"]) / 1e6

    def refuse(self, handler, reason: str) -> None:
        self.refused.append(reason)
        body = json.dumps({"type": "error", "error": {"type": "invalid_request_error", "message": f"refused by the relay: {reason}"}}).encode()
        handler.send_response(400)
        handler.send_header("Content-Type", "application/json")
        handler.send_header("Content-Length", str(len(body)))
        handler.end_headers()
        handler.wfile.write(body)

    def handle(self, handler) -> None:
        body = handler.rfile.read(int(handler.headers.get("Content-Length", 0)))
        with self.lock:  # one request at a time, so that the limits hold
            if reason := self.objection(handler.path, body):
                return self.refuse(handler, reason)
            self.count += 1
            most = self.most(body)
            self.spent += most  # until the real usage is known
            self.estimated += 1
            (self.record / f"{self.count:03}-request.json").write_bytes(body)
            headers = {k: handler.headers[k] for k in PASSED if handler.headers[k]} | {"x-api-key": self.key}
            connection = self.upstream()
            connection.request("POST", handler.path, body, headers)
            response = connection.getresponse()
            answer = self.pass_back(handler, response)
            connection.close()
            real = self.cost(answer) if response.status == 200 else 0.0  # the provider does not charge for a request it rejects
            if real is not None:
                self.spent += real - most
                self.estimated -= 1

    def pass_back(self, handler, response) -> str:
        """Reads the answer to its end, also when the box no longer listens: only the end tells the cost."""
        listening = True
        handler.send_response(response.status)
        handler.send_header("Content-Type", response.getheader("Content-Type", "application/json"))
        handler.end_headers()
        with open(self.record / f"{self.count:03}-answer.txt", "wb") as record:
            while chunk := response.read1(65536):
                record.write(chunk)
                try:
                    if listening:
                        handler.wfile.write(chunk)
                        handler.wfile.flush()
                except OSError:
                    listening = False
        return (self.record / f"{self.count:03}-answer.txt").read_text(errors="replace")

    def cost(self, answer: str) -> float | None:
        """From the usage in the stream: the start reports the input, the last delta the output. None when the stream is not complete."""
        usage, seen = {}, set()
        for line in answer.splitlines():
            if line.startswith("data: {"):
                try:
                    event = json.loads(line[6:])
                except ValueError:
                    return None
                seen.add(event.get("type"))
                usage |= {k: v for k, v in (event.get("message", event).get("usage") or {}).items() if v is not None}
        if not {"message_start", "message_delta", "message_stop"} <= seen:
            return None
        price, written = self.config["price_per_million"], usage.get("cache_creation") or {}
        hour = written.get("ephemeral_1h_input_tokens", 0)
        return (usage.get("input_tokens", 0) * price["input"] + usage.get("output_tokens", 0) * price["output"] + usage.get("cache_read_input_tokens", 0) * price["cache_read"]
                + hour * price["cache_write_1h"] + (usage.get("cache_creation_input_tokens", 0) - hour) * price["cache_write_5m"]) / 1e6
