"""A stand-in for the model behind Claude Code: a local web server that answers with prepared turns. No model, no cost, the same every time.

It lets the real Claude Code program carry out chosen tool calls, so that its limits can be tested. Every request is kept in `requests`.
"""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def tool(name: str, **values) -> dict:
    return {"type": "tool_use", "name": name, "input": values}


def results(request: dict) -> list[dict]:
    """The tool calls of a request with their results, in the order of the calls: {"input", "text", "error"}. Claude Code returns the results of
    calls made together in the order in which they finish, so they are matched by number, not by place."""
    blocks = [b for m in request["messages"] if isinstance(m["content"], list) for b in m["content"]]
    returned = {b["tool_use_id"]: b for b in blocks if b.get("type") == "tool_result"}
    found = []
    for call in (b for b in blocks if b.get("type") == "tool_use" and b["id"] in returned):
        content = returned[call["id"]].get("content") or ""
        text = content if isinstance(content, str) else "\n".join(c.get("text", "") for c in content)
        found.append({"input": call["input"], "text": text, "error": bool(returned[call["id"]].get("is_error"))})
    return found


class ScriptedModel:
    """`turns[n]` answers the request that follows n answers: a list of tool() calls, or a function of the request that returns the final text."""

    def __init__(self, turns: list):
        self.turns, self.requests, model = turns, [], self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if not self.path.startswith("/v1/messages?") and self.path != "/v1/messages":
                    return self.send_error(404)
                model.requests.append(request)
                body = model.answer(request)
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *_):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.server.server_address[1]

    def __enter__(self):
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        return self

    def __exit__(self, *_):
        self.server.shutdown()
        self.server.server_close()

    def script(self, request: dict) -> list:
        """Which turns answer this request; a subclass can give helpers their own."""
        return self.turns

    def answer(self, request: dict) -> bytes:
        turns = self.script(request)
        turn = turns[min(sum(m["role"] == "assistant" for m in request["messages"]), len(turns) - 1)]
        blocks = turn if isinstance(turn, list) else [{"type": "text", "text": turn(request)}]
        usage = {"input_tokens": 0, "output_tokens": 0}
        events = [{"type": "message_start", "message": {"id": f"msg_{len(self.requests)}", "type": "message", "role": "assistant", "model": request["model"],
                                                        "content": [], "stop_reason": None, "stop_sequence": None, "usage": usage}}]
        for i, b in enumerate(blocks):
            if b["type"] == "text":
                start, delta = {"type": "text", "text": ""}, {"type": "text_delta", "text": b["text"]}
            else:
                start, delta = b | {"id": f"toolu_{len(self.requests)}_{i}", "input": {}}, {"type": "input_json_delta", "partial_json": json.dumps(b["input"])}
            events += [{"type": "content_block_start", "index": i, "content_block": start}, {"type": "content_block_delta", "index": i, "delta": delta},
                       {"type": "content_block_stop", "index": i}]
        events += [{"type": "message_delta", "delta": {"stop_reason": "tool_use" if isinstance(turn, list) else "end_turn", "stop_sequence": None}, "usage": usage}, {"type": "message_stop"}]
        return "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events).encode()
