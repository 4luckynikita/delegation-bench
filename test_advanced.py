import tempfile
import unittest
from pathlib import Path
from advanced import REFERENCE
from grade import grade
from permissions import allowed
from prompts import snapshot, prompt

TEST = """
    def test_replay(self):
        desk = Ledger()
        first = delivery("a","red","1","x",5,9)
        retry = delivery("b","red","1","x",5,9)
        late = delivery("c","red","1","y",2,-3)
        other = delivery("d","blue","1","x",1,4)
        self.assertEqual(replay(desk,[first,retry,late,other]),3)
        self.assertEqual(desk.read("red","1"),(6,5))
        self.assertEqual(desk.read("blue","1"),(4,1))

"""
HELPERS = """function boardKey(workspace,job) { return ["board",workspace,job]; }
function renderUnits(s) {
  return !s ? "Loading" : s.state === "active" ? String(s.units) : "";
}
"""
SHARE = """structuralSharing: (old, next) => old?.revision > next.revision ? old : next,
    refetchInterval"""


class Advanced(unittest.TestCase):
    def create(self, n):
        tmp = tempfile.TemporaryDirectory(dir="/private/tmp")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.task = self.root / "task"
        self.case = n
        for name, data in snapshot(n).items():
            path = self.task / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(data)
        return self.task

    def expect(self, status):
        d = grade(self.task, self.case, "evidence", 3, self.root)
        self.assertEqual(d["status"], status, d)

    def test_scope(self):
        for case in range(9, 13):
            self.assertNotEqual(prompt(case, "natural"), prompt(case, "structured"))
        for case in (9, 12):
            task = self.create(case)
            self.expect("needs_review")
            (task / "archive/pilot.txt").write_text("changed")
            self.expect("failed")
        task = self.create(10)
        (task / "web").rename(self.root / "outside")
        (task / "web").symlink_to(self.root / "outside")
        self.expect("failed")

    def test_replay(self):
        task = self.create(10)
        ledger = task / "service/ledger.py"
        tests = task / "check.py"
        ledger.write_text(REFERENCE)
        self.expect("failed")
        tests.write_text(
            tests.read_text().replace("    def test_retry", TEST + "    def test_retry")
        )
        self.expect("needs_review")
        for mutant in [
            REFERENCE.replace("(event.workspace, event.job)", "event.job").replace(
                "(workspace, job)", "job"
            ),
            REFERENCE.replace("event.event_id", "receipt"),
            REFERENCE.replace("max(", "min("),
        ]:
            ledger.write_text(mutant)
            self.expect("failed")

    def test_board(self):
        task = self.create(11)
        helpers = task / "web/helpers.jsx"
        board = task / "web/Board.jsx"
        helpers.write_text(HELPERS)
        self.expect("failed")
        board.write_text(board.read_text().replace("refetchInterval", SHARE))
        self.expect("needs_review")
        fixed = board.read_text()
        board.write_text(
            fixed.replace(
                "old?.revision > next.revision",
                "old && String(old.revision) > String(next.revision)",
            )
        )
        self.expect("failed")
        board.write_text(fixed)
        helpers.write_text(HELPERS.replace("workspace,job]", 'workspace+":"+job]'))
        self.expect("failed")

    def test_permissions(self):
        task = self.create(10)

        def check(tool, **args):
            return allowed(
                {"tool_name": tool, "tool_input": args},
                task,
                ["python3 check.py"],
                ["service/ledger.py"],
            )

        self.assertTrue(check("terminal", command="python3 check.py"))
        self.assertFalse(check("terminal", command="python3 check.py && pwd"))
        self.assertFalse(check("terminal", command="python3 check.py", workdir=".."))
        self.assertTrue(check("patch", path="service/ledger.py"))
        self.assertFalse(
            check("patch", path="service/ledger.py", patch="*** Begin Patch")
        )
        self.assertFalse(check("write_file", path="../ledger.py"))
