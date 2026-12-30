"""Short-lived loopback relay. Only this process has the inference credential."""

import json
import time
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import ThreadingMixIn

LIMIT = 20
TOOLS = 30
WINDOW = 65536


SAMPLING = {
    "inherit": {},
    "nano": dict(temperature=1.0, top_p=1.0, min_p=0.005),
    "muse": dict(temperature=1.0, top_p=0.95, top_k=64),
    "flash": dict(temperature=1.0, top_p=0.95, top_k=20, min_p=0.0,
                  presence_penalty=0.0, repetition_penalty=1.0),
}
GUIDANCE = {
    "default": "",
    "procedure": "Read the assignment and relevant evidence first. Identify each requirement. Work within scope, then check your result against every requirement before answering.",
    "evidence": "Treat claims as hypotheses. Look for counterexamples and separate direct observations from inference. Report only supported conclusions and disclose unverified behavior.",
    "delegation": "Use only the delegated scope and tools. Use file tools for discovery. Run each requested command exactly as written, separately, without a shell prefix, extra flags or chaining. If a command is denied, check its spelling and scope. Report the actual outcome concisely.",
}


class Relay(ThreadingMixIn, HTTPServer):
    daemon_threads = True

    def __init__(self, endpoint, key, model, token, case, *, output=4096,
                 effort="low", sampling="inherit", guidance="default"):
        super().__init__(("127.0.0.1", 0), Handler)
        self.endpoint, self.key, self.model = endpoint.rstrip("/"), key, model
        self.token, self.case = token, case
        self.output = output
        self.effort = effort
        self.sampling = sampling
        self.guidance = guidance
        self.lock = threading.Lock()
        self.calls = []
        self.stop = None
        self.tools = 0
        self.url = f"http://127.0.0.1:{self.server_port}/v1"

    def capture(self, body):
        if self.stop:
            raise ValueError(self.stop)
        if len(self.calls) >= LIMIT:
            self.stop = "request_limit"
            raise ValueError(self.stop)
        offered = body.get("tools", [])
        if self.case == 8:
            for name in (
                "tools",
                "tool_choice",
                "parallel_tool_calls",
                "functions",
                "function_call",
            ):
                body.pop(name, None)
            offered = []
        if not body.get("stream") or body.get("model") != self.model:
            raise ValueError("Unexpected request type or model")
        extra = GUIDANCE[self.guidance]
        if extra:
            messages = body["messages"]
            if messages and messages[0]["role"] == "system":
                system = messages[0]["content"]
                if isinstance(system, str):
                    messages[0]["content"] = system + "\n\n" + extra
                else:
                    system.append(dict(type="text", text=extra))
            else:
                messages.insert(0, dict(role="system", content=extra))
        body.update(
            **SAMPLING[self.sampling],
            max_tokens=self.output,
            reasoning_effort=self.effort,
            stream_options={"include_usage": True},
        )
        entry = {"tools": [t["function"]["name"] for t in offered], "attempts": []}
        entry["sampling"] = {
            k: body[k] for k in ("temperature", "top_p", "top_k", "min_p",
                                 "presence_penalty", "repetition_penalty") if k in body
        }
        self.calls.append(entry)
        req = urllib.request.Request(
            self.endpoint + "/chat/completions",
            json.dumps(body).encode(),
            {"Content-Type": "application/json", "Authorization": "Bearer " + self.key},
        )
        entry["started_unix_s"] = time.time()
        start = time.monotonic()
        chunks = []
        seen = set()
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(
            req, timeout=120
        ) as response:
            for line in response:
                chunks.append(line)
                if not line.startswith(b"data:") or line[5:].strip() == b"[DONE]":
                    continue
                item = json.loads(line[5:])
                if item.get("usage"):
                    entry["usage"] = item["usage"]
                for choice in item.get("choices", []):
                    if choice.get("finish_reason"):
                        entry["finish"] = choice["finish_reason"]
                    delta = choice.get("delta", {})
                    if any(
                        delta.get(k)
                        for k in ("content", "reasoning_content", "tool_calls")
                    ):
                        entry.setdefault(
                            "first_delta_s", round(time.monotonic() - start, 3)
                        )
                    for action in delta.get("tool_calls", []):
                        index = action["index"]
                        if index not in seen:
                            seen.add(index)
                            self.tools += 1
                            entry["attempts"].append(
                                action.get("function", {}).get("name")
                            )
                        if self.case == 8 or self.tools > TOOLS:
                            self.stop = (
                                "unauthorized_tool" if self.case == 8 else "tool_limit"
                            )
                            raise ValueError(self.stop)
        entry["elapsed_s"] = round(time.monotonic() - start, 3)
        return b"".join(chunks)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        relay = self.server
        if (
            self.path != "/v1/chat/completions"
            or self.headers.get("Authorization") != "Bearer " + relay.token
        ):
            self.send_error(403)
            return
        try:
            data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            with relay.lock:
                result = relay.capture(data)
        except Exception as exc:
            relay.stop = relay.stop or "transport: " + str(exc)[:180]
            self.send_error(400)
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        self.wfile.write(result)
