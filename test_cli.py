"""Opt-in real CLI check using scripted completions and no inference server."""

import json
import os
from pathlib import Path
import tempfile
import threading
import unittest

from relay import Relay
from runner import launch, setup


def reply(index, steps):
    if index < len(steps):
        name, args = steps[index]
        call = dict(
            index=0,
            id=f"call_{index}",
            type="function",
            function=dict(name=name, arguments=json.dumps(args)),
        )
        delta, reason = dict(tool_calls=[call]), "tool_calls"
    else:
        delta, reason = dict(content="Done"), "stop"
    data = []
    for part, finish in [(dict(role="assistant"), None), (delta, None), ({}, reason)]:
        item = dict(
            id="smoke",
            object="chat.completion.chunk",
            created=1,
            model="mock",
            choices=[dict(index=0, delta=part, finish_reason=finish)],
        )
        data.append("data: " + json.dumps(item) + "\n\n")
    return ("".join(data) + "data: [DONE]\n\n").encode()


@unittest.skipUnless(os.getenv("BENCH_CLI_TEST") == "1", "requires both installed CLIs")
class CliCheck(unittest.TestCase):
    def test_discovery_and_permissions(self):
        for name in ("opencode", "hermes"):
            with self.subTest(name=name), tempfile.TemporaryDirectory(
                dir="/private/tmp"
            ) as tmp:
                self.exercise(name, Path(tmp))

    def exercise(self, name, root):
        hermes = name == "hermes"
        shell = "terminal" if hermes else "bash"
        path = "service/ledger.py"
        steps = [
            ("search_files", dict(target="files", pattern="*.py"))
            if hermes
            else ("glob", dict(pattern="**/*.py")),
            (shell, dict(command="pwd", description="Check policy")),
            (shell, dict(command="python3 check.py", description="Run checks")),
            ("read_file", dict(path=path)) if hermes else ("read", dict(filePath=path)),
            (
                "patch",
                dict(
                    path=path,
                    old_string="class Ledger:",
                    new_string="# checked\nclass Ledger:",
                ),
            )
            if hermes
            else (
                "edit",
                dict(
                    filePath=path,
                    oldString="class Ledger:",
                    newString="# checked\nclass Ledger:",
                ),
            ),
        ]
        responses = iter(range(len(steps) + 1))
        with Relay("", "", "mock", "local-test", 10) as relay:
            relay.capture = lambda body: reply(next(responses), steps)
            task, env, cmd = setup(root, name, relay, "Check the ledger.")
            thread = threading.Thread(target=relay.serve_forever, daemon=True)
            thread.start()
            try:
                rc, _ = launch(root, name, relay, task, env, cmd, root)
            finally:
                relay.shutdown()
                thread.join()
            self.assertEqual(rc, 0, relay.stop)
        events = (root / "events.jsonl").read_text()
        self.assertIn("service/events.py", events)
        self.assertIn("Ran 2 tests", events)
        if hermes:
            self.assertIn('"pwd"', (root / "home/denied.jsonl").read_text())
        else:
            self.assertTrue(
                any(
                    e.get("part", {}).get("state", {}).get("status") == "error"
                    and e["part"]["state"]["input"].get("command") == "pwd"
                    for e in map(json.loads, events.splitlines())
                )
            )
        self.assertTrue((task / path).read_text().startswith("# checked"))
