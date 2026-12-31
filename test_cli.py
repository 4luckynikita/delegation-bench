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

    def test_hermes_fieldwork(self):
        from fieldwork import CASES
        from grade import grade
        from prompts import prompt
        from runner import parse

        item = CASES[13]
        steps = [
            ("read_file", dict(path="solution.py")),
            ("read_file", dict(path="check.py")),
            (
                "write_file",
                dict(path="solution.py", content=item.source(item.reference)),
            ),
            (
                "write_file",
                dict(
                    path="check.py",
                    content=item.workspace()["check.py"].decode()
                    + item.regression
                    + "\n",
                ),
            ),
            ("terminal", dict(command="python3 check.py", description="Run checks")),
        ]
        with tempfile.TemporaryDirectory(dir="/private/tmp") as tmp, Relay(
            "", "", "mock", "local-test", 13
        ) as relay:
            root = Path(tmp)
            responses = iter(range(len(steps) + 1))
            relay.capture = lambda body: reply(next(responses), steps)
            task, env, cmd = setup(root, "hermes", relay, prompt(13, "structured"))
            thread = threading.Thread(target=relay.serve_forever, daemon=True)
            thread.start()
            try:
                rc, _ = launch(root, "hermes", relay, task, env, cmd, root)
            finally:
                relay.shutdown()
                thread.join()
            self.assertEqual(rc, 0, relay.stop)
            answer, tools, finished = parse(root / "events.jsonl", "hermes")
            self.assertTrue(finished)
            self.assertEqual(tools, 5)
            events = [
                json.loads(line)
                for line in (root / "events.jsonl").read_text().splitlines()
                if line.startswith("{")
            ]
            results = [e for e in events if e["type"] == "tool_result"]
            self.assertFalse(any(e.get("is_error") for e in results))
            self.assertEqual(results[-1]["name"], "terminal")
            self.assertEqual(json.loads(results[-1]["output"])["exit_code"], 0)
            result = grade(task, 13, answer, tools, root)
            self.assertEqual(result["status"], "needs_review", result)
