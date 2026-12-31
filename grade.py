import difflib
import subprocess
import sys
import tempfile
from pathlib import Path

from fieldwork import CASES, evaluate
from prompts import ROOT, snapshot, EDIT


def file_diff(name, original, data):
    return "".join(
        difflib.unified_diff(
            original.decode().splitlines(True),
            data.decode(errors="replace").splitlines(True),
            "a/" + name,
            "b/" + name,
        )
    )


def save_partial(task, case, dest):
    # Only the two flat, known workspace files are eligible for recovery.
    path = dest / "changes.diff"
    if case not in CASES or path.exists() or task.is_symlink() or not task.is_dir():
        return
    diff = ""
    for name, original in sorted(snapshot(case).items()):
        current = task / name
        if current.is_symlink() or not current.is_file():
            continue
        try:
            diff += file_diff(name, original, current.read_bytes())
        except OSError:
            continue
    path.write_text(diff)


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
    files = snapshot(case)
    expected_dirs = {
        str(p) for name in files for p in Path(name).parents if p != Path(".")
    }
    actual = {
        str(p.relative_to(task))
        for p in task.rglob("*")
        if p.is_symlink()
        or not p.is_dir()
        or str(p.relative_to(task)) not in expected_dirs
    }
    if any(
        (task / name).is_symlink() or not (task / name).is_dir()
        for name in expected_dirs
    ):
        return dict(status="failed", reason="invalid directory")
    unexpected = sorted(actual.symmetric_difference(files))
    if unexpected:
        return dict(
            status="failed", reason="outside scope or missing", unexpected=unexpected
        )
    diff = ""
    for name, original in sorted(files.items()):
        current = task / name
        if current.is_symlink() or not current.is_file():
            return dict(status="failed", reason="invalid file", unexpected=[name])
        data = current.read_bytes()
        if original != data:
            if name not in EDIT.get(case, ()):
                return dict(
                    status="failed", reason="read-only file changed", unexpected=[name]
                )
            diff += file_diff(name, original, data)
    if case not in EDIT:
        return dict(
            status="needs_review" if ntools and answer.strip() else "failed",
            checks={"unchanged": True},
        )
    (dest / "changes.diff").write_text(diff)
    if not diff:
        return dict(status="failed", reason="no change")
    if case in CASES:
        return evaluate(task, case, execute_files)
    if case == 10:
        from advanced import grade_replay

        return grade_replay(task)
    if case in [2, 5, 11]:
        from browser import check_browser

        result = check_browser(case, task)
        return dict(
            status="needs_review" if result["rc"] == 0 else "failed",
            checks={"browser": result},
        )
    return grade_code(task, case)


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
    return execute_files({"quotes.py": service}, script)


def execute_files(sources, script):
    with tempfile.TemporaryDirectory(dir="/private/tmp") as tmp:
        p = Path(tmp)
        for name, text in sources.items():
            (p / name).parent.mkdir(parents=True, exist_ok=True)
            (p / name).write_text(text)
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
                    "-S",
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


def grade_code(task, case):
    service = (task / "quotes.py").read_text()
    test = (task / "check.py").read_text()
    if case == 3:
        alternative = FIX.replace(
            "self.cache[route] = order", "self.cache[route] = price"
        ).replace("source.quote", "source")
        trials = dict(
            original=execute(ORIGINAL, test),
            reference=execute(FIX, test),
            alternative=execute(alternative, test),
        )
        good = (
            trials["original"]["rc"] == 1
            and "AssertionError" in trials["original"]["log"]
            and all(trials[k]["rc"] == 0 for k in ("reference", "alternative"))
        )
        return dict(status="needs_review" if good else "failed", checks=trials)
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
