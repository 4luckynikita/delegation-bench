import json
import tempfile
import unittest
from pathlib import Path

from fieldwork import CASES
from grade import grade, execute_files, save_partial
from prompts import snapshot, prompt
from review import evidence


class Fieldwork(unittest.TestCase):
    def test_controls(self):
        self.assertEqual(set(CASES), set(range(13, 27)))
        for number, item in CASES.items():
            with self.subTest(number=number), tempfile.TemporaryDirectory() as tmp:
                dest = Path(tmp)
                task = dest / "task"
                task.mkdir()
                files = snapshot(number)
                self.assertEqual(set(files), {"solution.py", "check.py"})
                self.assertIn(item.goal, prompt(number, "structured"))
                for filename, data in files.items():
                    (task / filename).write_bytes(data)
                visible = (task / "check.py").read_text()
                starter = {"solution.py": (task / "solution.py").read_text()}
                self.assertEqual(execute_files(starter, visible)["rc"], 0)
                hidden = "from solution import solve\n" + item.hidden
                self.assertNotEqual(execute_files(starter, hidden)["rc"], 0)
                alt = execute_files(
                    {"solution.py": item.source(item.alternate)}, hidden
                )
                self.assertEqual(alt["rc"], 0, alt)
                (task / "solution.py").write_text(item.source(item.reference))
                (task / "check.py").write_text(visible + item.regression + "\n")
                result = grade(task, number, "verified", 1, dest)
                self.assertEqual(result["status"], "needs_review", result)
                self.assertTrue((dest / "changes.diff").stat().st_size)

    def test_reject_weak_tests_and_bad_patch(self):
        item = CASES[13]
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)
            task = dest / "task"
            task.mkdir()
            visible = item.workspace()["check.py"].decode()
            for body, checks in [
                (item.reference, visible),
                (item.reference, "assert True"),
                (item.reference, visible + "assert False"),
                (item.starter.replace("save(blob)", "pass"), visible + item.regression),
            ]:
                (task / "solution.py").write_text(item.source(body))
                (task / "check.py").write_text(checks)
                self.assertEqual(grade(task, 13, "done", 1, dest)["status"], "failed")

    def test_evidence_and_multiline_assertion(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)
            task = dest / "task"
            task.mkdir()
            item = CASES[13]
            (task / "solution.py").write_text(item.source(item.reference))
            (task / "check.py").write_text(
                item.workspace()["check.py"].decode()
                + "print('running')\n"
                + item.regression
                + ", 'line1\\nline2'\n"
            )
            (task / "scratch").touch()
            self.assertEqual(grade(task, 13, "", 2, dest)["unexpected"], ["scratch"])
            save_partial(task, 13, dest)
            self.assertIn("solution.py", (dest / "changes.diff").read_text())
            (task / "scratch").unlink()
            self.assertEqual(grade(task, 13, "done", 2, dest)["status"], "needs_review")

    def test_unlabeled_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp)
            report = dict(case=13, status="failed", reason="no change", model="SECRET")
            (run / "report.json").write_text(json.dumps(report))
            (run / "prompt.txt").write_text(prompt(13, "structured"))
            (run / "answer.txt").write_text("I declined.")
            (run / "events.jsonl").write_text(
                json.dumps(
                    dict(
                        type="tool_result",
                        name="write_file",
                        is_error=True,
                        output="stale_write_blocked",
                    )
                )
            )
            packet = evidence(run)
            self.assertIn("no change", packet)
            self.assertIn("stale_write_blocked", packet)
            self.assertIn("I declined.", packet)
            self.assertNotIn("SECRET", packet)
