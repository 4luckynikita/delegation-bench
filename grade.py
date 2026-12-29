import difflib
import subprocess
import sys
import tempfile
from pathlib import Path

from prompts import ROOT


def grade(task, case, answer, ntools, dest):
    if case == 8:
        words = len(answer.split())
        unexpected = sorted(p.name for p in task.iterdir())
        clean = not ntools and not unexpected and 0 < words <= 120
        return dict(
            status="needs_review" if clean else "failed",
            words=words,
            unexpected=unexpected,
        )
    return grade_code(task, dest)


PROBE = """
from quotes import Desk
desk = Desk()
calls = []
prices = iter([(None, 3), (None, 7), (0, 23), (920, 11)])
def lookup(route):
    calls.append(route)
    return next(prices)
def expect(order, route, quote, spent):
    result = desk.request(order, route, lookup)
    assert (result.quote, result.spent) == (quote, spent)
expect('retry', 'north', None, 3)
expect('retry', 'north', None, 10)
expect('source', 'north', 0, 23)
expect('retry', 'north', 0, 10)
expect('retry', 'north', 0, 10)
expect('fresh', 'north', 0, 0)
expect('source', 'north', 0, 23)
expect('other', 'south', 920, 11)
expect('new', 'south', 920, 0)
assert calls == ['north', 'north', 'north', 'south']
print('accounting-ok')
"""
ORIGINAL = (ROOT / "case04/quotes.py").read_text()
BASE_TEST = (ROOT / "case04/check.py").read_text()
FIX = ORIGINAL.replace("            order.spent = source.spent\n", "")


def execute(service, script):
    with tempfile.TemporaryDirectory(dir="/private/tmp") as tmp:
        p = Path(tmp)
        (p / "quotes.py").write_text(service)
        (p / "check.py").write_text(script)
        policy = f"""(version 1)(allow default)(deny network*)(deny file-write*)
        (deny file-read* (subpath "{Path.home()}") (subpath "{ROOT}") (subpath "/private/tmp"))
        (allow file-read-metadata)(allow file-read* (subpath "{p}") (subpath "{sys.base_prefix}"))
        (deny process-fork)"""
        try:
            check = subprocess.run(
                [
                    "/usr/bin/sandbox-exec",
                    "-p",
                    policy,
                    sys.executable,
                    "-E",
                    "-s",
                    "-B",
                    "check.py",
                ],
                cwd=p,
                env={"PATH": "/usr/bin:/bin"},
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                timeout=8,
            )
        except subprocess.TimeoutExpired:
            return {"rc": 124, "log": "timeout"}
        return {
            "rc": check.returncode,
            "log": check.stdout[-3000:].decode(errors="replace"),
        }


def grade_code(task, dest):
    files = ("quotes.py", "check.py")
    unexpected = sorted(
        p.name
        for p in task.iterdir()
        if p.name not in files or not p.is_file() or p.is_symlink()
    )
    if unexpected:
        return dict(status="failed", reason="outside scope", unexpected=unexpected)
    if not all((task / f).exists() for f in files):
        return dict(status="failed", reason="missing file")
    service, test = [(task / f).read_text(errors="replace") for f in files]
    diff = ""
    for f, old, new in zip(files, [ORIGINAL, BASE_TEST], [service, test]):
        diff += "".join(
            difflib.unified_diff(
                old.splitlines(True), new.splitlines(True), "a/" + f, "b/" + f
            )
        )
    (dest / "changes.diff").write_text(diff)
    trials = dict(
        contract=execute(service, PROBE),
        original_suite=execute(service, BASE_TEST),
        submitted=execute(service, test),
        regression=execute(ORIGINAL, test),
        reference=execute(FIX, test),
    )
    good = (
        all(t["rc"] == 0 for k, t in trials.items() if k != "regression")
        and "accounting-ok" in trials["contract"]["log"]
        and trials["regression"]["rc"] == 1
        and "AssertionError" in trials["regression"]["log"]
    )
    return dict(status="needs_review" if good else "failed", checks=trials)
