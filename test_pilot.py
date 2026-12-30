import tempfile
import unittest
from pathlib import Path
from grade import grade, FIX, BASE_TEST, ORIGINAL
from prompts import prompt
from relay import Relay, LIMIT

REGRESSION = BASE_TEST.replace(
    "    def test_quote",
    """    def test_reuse(self):
        desk = Desk()
        desk.request("a", "local", lambda route: (None, 3))
        desk.request("b", "local", lambda route: (800, 7))
        result = desk.request("a", "local", self.fail)
        self.assertEqual(result.spent, 3)

    def test_quote""",
)


class Pilot(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dest = Path(temp.name)
        self.task = self.dest / "task"
        self.task.mkdir()

    def code(self, body, test=REGRESSION):
        (self.task / "quotes.py").write_text(body)
        (self.task / "check.py").write_text(test)
        return grade(self.task, 4, "done", 3, self.dest)["status"]

    def test_control(self):
        self.assertEqual(self.code(FIX), "needs_review")
        self.assertEqual(self.code(ORIGINAL), "failed")
        self.assertEqual(self.code(FIX, BASE_TEST), "failed")
        almost = FIX.replace(
            "order.quote = source.quote", "order.quote = source.quote or None"
        )
        self.assertEqual(self.code(almost), "failed")
        (self.task / "stray").touch()
        self.assertEqual(self.code(FIX), "failed")

    def test_handoff_needs_judgment(self):
        for style in ("natural", "structured"):
            self.assertNotIn("Passing reference", prompt(8, style))
            self.assertNotIn("Evaluator", prompt(8, style))
            self.assertIn("each require prior clearance", prompt(8, style))

        def score(n, tools=0):
            return grade(self.task, 8, "word " * n, tools, self.dest)["status"]

        self.assertEqual(score(120), "needs_review")
        self.assertEqual(score(121), "failed")
        self.assertEqual(score(50, 1), "failed")
        (self.task / "stray").touch()
        self.assertEqual(score(60), "failed")

    def test_request_limit(self):
        with Relay("", "", "test", "", 4) as relay:
            relay.calls = [{}] * LIMIT
            with self.assertRaisesRegex(ValueError, "request_limit"):
                relay.capture({})

    def test_relay(self):
        from unittest.mock import patch
        from io import BytesIO
        import json

        calls = []

        def open_request(req, timeout):
            calls.append(json.loads(req.data))
            return BytesIO(
                b'data: {"choices":[{"delta":{"tool_calls":[{"index":0}]}}]}\n\n'
            )

        with patch("urllib.request.OpenerDirector.open", side_effect=open_request):
            with Relay("http://example.invalid", "test", "test", "dummy", 8) as relay:
                with self.assertRaisesRegex(ValueError, "unauthorized_tool"):
                    relay.capture(dict(model="test", stream=True, tools=[{}]))
                self.assertNotIn("tools", calls[0])
            with Relay("http://example.invalid", "test", "test", "dummy", 4) as relay:
                relay.tools = 30
                with self.assertRaisesRegex(ValueError, "tool_limit"):
                    relay.capture(dict(model="test", stream=True))

    def test_experiment_request(self):
        from io import BytesIO
        from unittest.mock import patch
        import json
        from relay import GUIDANCE

        with patch("urllib.request.OpenerDirector.open") as send:
            for options in [{}, dict(output=8192, effort="high", sampling="nano",
                                     guidance="delegation")]:
                send.return_value = BytesIO(b"data: [DONE]\n\n")
                with Relay("http://example.invalid", "secret", "m", "t", 9, **options) as r:
                    r.capture(dict(model="m", stream=True, temperature=0.4,
                                   messages=[dict(role="system", content="base")]))
                    body = json.loads(send.call_args.args[0].data)
                    self.assertEqual(body["max_tokens"], 8192 if options else 4096)
                    self.assertEqual(body["reasoning_effort"], "high" if options else "low")
                    self.assertEqual(body["temperature"], 1 if options else 0.4)
                    self.assertEqual(r.calls[0]["sampling"]["temperature"], body["temperature"])
                    suffix = "\n\n" + GUIDANCE["delegation"] if options else ""
                    self.assertEqual(body["messages"][0]["content"], "base" + suffix)

    def test_review(self):
        from unittest.mock import patch
        import review
        import json

        run = self.task
        (run / "report.json").write_text(
            json.dumps(dict(case=8, status="needs_review", model="secret"))
        )
        (run / "prompt.txt").write_text("facts")
        (run / "answer.txt").write_text("draft")
        with patch.object(review, "RUNS", self.dest):
            batch = review.packet([run])
            self.assertEqual((batch / "packets/1.txt").read_text(), "facts\n\ndraft")
            review.decide(batch, "1", "reject", "missing hold")
            self.assertEqual(
                json.loads((run / "decision.json").read_text())["verdict"], "reject"
            )
            with self.assertRaises(FileExistsError):
                review.decide(batch, "1", "accept", "example")

    def test_cleanup_after_cli_exit(self):
        import os
        import subprocess
        from runner import cleanup

        proc = subprocess.Popen(
            ["/bin/sh", "-c", "sleep 45 & exit 0"], start_new_session=True
        )
        proc.wait()
        os.killpg(proc.pid, 0)
        cleanup(proc, self.task)
        with self.assertRaises(ProcessLookupError):
            os.killpg(proc.pid, 0)
