"""Grade real browser behavior. The API calls the submitted handler in a restricted process."""

import json
import socket
import subprocess
import threading
import time
from contextlib import contextmanager

from prompts import ROOT


@contextmanager
def orders_api(task):
    import uvicorn
    from fastapi import FastAPI
    from grade import execute

    api = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    service = (task / "orders.py").read_text()
    receipts = []

    @api.post("/api/orders")
    def accept(payload: dict):
        script = (
            "import json, quotes\nprint(json.dumps(quotes.accept("
            + repr(payload)
            + ")))"
        )
        result = execute(service, script)
        if result["rc"]:
            return {"error": "handler failed"}
        data = json.loads(result["log"])
        receipts.append(data)
        return data

    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        server = uvicorn.Server(
            uvicorn.Config(
                api, log_level="error", lifespan="off", ws="none", loop="asyncio"
            )
        )
        thread = threading.Thread(
            target=server.run, kwargs=dict(sockets=[sock]), daemon=True
        )
        thread.start()
        try:
            deadline = time.monotonic() + 5
            while not server.started:
                if not thread.is_alive() or time.monotonic() > deadline:
                    raise RuntimeError("Local fixture failed to start")
                time.sleep(0.01)
            yield f"http://127.0.0.1:{sock.getsockname()[1]}", receipts
        finally:
            server.should_exit = True
            thread.join(3)


def replay(task, origin):
    try:
        proc = subprocess.run(
            ["node", "browser.mjs", str(task.resolve()), origin],
            cwd=ROOT,
            timeout=25,
            capture_output=True,
            text=True,
        )
    except subprocess.TimeoutExpired:
        return dict(rc=124, log="Browser timed out")
    return dict(rc=proc.returncode, log=(proc.stdout + proc.stderr)[-1600:])


def check_browser(case, task):
    if case == 11:
        return replay(task, "http://board.test")
    if case == 5:
        return replay(task, "http://jobs.test")
    with orders_api(task) as (origin, receipts):
        result = replay(task, origin)
        if not result["rc"] and receipts != [
            {"id": "s42", "display": "indigo"},
            {"id": "s43", "display": "untagged"},
            {"id": "s44", "display": "green space"},
        ]:
            return dict(rc=1, log="Unexpected API receipts")
        return result
