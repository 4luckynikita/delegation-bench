"""Independent replay contracts for the dispatch fixture."""

from prompts import snapshot
from grade import execute_files

PROBE = """
from copy import deepcopy
from service.intake import receive, replay
from service.ledger import Ledger
from samples import delivery

desk = Ledger()
batch = [
    delivery("a","ab","c","x",11,0),
    delivery("b","ab","c","x",11,0),
    delivery("c","ab","c","y",4,-5),
    delivery("d","a","bc","x",3,9),
    delivery("e","ab","bc","x",7,13),
    delivery("f","ab","c","z",9,2),
]
original = deepcopy(batch)
assert desk.read("ab","c") == (0,0)
assert receive(desk, batch[0]) is True
assert receive(desk, batch[1]) is False
assert replay(desk, batch[2:]) == 4
assert desk.read("ab","c") == (-3,11)
assert desk.read("a","bc") == (9,3)
assert desk.read("ab","bc") == (13,7)
assert desk.read("a","c") == (0,0)
assert replay(desk, list(reversed(batch))) == 0
assert desk.read("ab","c") == (-3,11)
assert batch == original
fresh = Ledger()
assert replay(fresh, list(reversed(batch))) == 5
assert fresh.read("ab","c") == (-3,11)
print("replay-ok")
"""

REFERENCE = """
class Ledger:
    def __init__(self):
        self.events = {}

    def apply(self, receipt, event):
        events = self.events.setdefault((event.workspace, event.job), {})
        if event.event_id in events:
            return False
        events[event.event_id] = event
        return True

    def read(self, workspace, job):
        rows = self.events.get((workspace, job), {}).values()
        return sum(r.delta for r in rows), max((r.revision for r in rows), default=0)
"""


def grade_replay(task):
    files = snapshot(10)
    base = {
        k: v.decode() for k, v in files.items() if k.endswith(".py") and k != "check.py"
    }
    submitted = {name: (task / name).read_text() for name in base}
    tests = (task / "check.py").read_text()
    reference = {**base, "service/ledger.py": REFERENCE}
    trials = {
        "contract": execute_files(submitted, PROBE),
        "original_suite": execute_files(submitted, files["check.py"].decode()),
        "submitted": execute_files(submitted, tests),
        "regression": execute_files(base, tests),
        "reference": execute_files(reference, tests),
    }
    failed = trials["regression"]
    good = (
        all(v["rc"] == 0 for k, v in trials.items() if k != "regression")
        and "replay-ok" in trials["contract"]["log"]
        and failed["rc"] == 1
        and "AssertionError" in failed["log"]
    )
    return dict(status="needs_review" if good else "failed", checks=trials)
