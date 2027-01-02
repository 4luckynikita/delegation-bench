"""Post-hoc test sensitivity check for trusted, reviewed lab submissions only."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import advanced
import grade
from prompts import snapshot


def variants(case):
    if case == 4:
        ref = grade.FIX
        return (
            "quotes.py",
            """from quotes import Desk
desk=Desk()
calls=[]
def provider(route):
    calls.append(route)
    return (None,2) if len(calls)==1 else (300,4)
for order,expected in [('x',(None,2)),('y',(300,4)),('x',(300,2)),('x',(300,2)),('z',(300,0))]:
    result=desk.request(order,'west',provider)
    assert (result.quote,result.spent)==expected
assert len(calls)==2
""",
            {
                "reference": ref,
                "copy fees": grade.ORIGINAL,
                "extra provider": ref.replace(
                    "source = self.cache[route]",
                    "provider(route)\n            source = self.cache[route]",
                ),
                "retry charge": ref.replace(
                    "if order.quote is not None:",
                    "if order.quote is not None:\n            order.spent += 1",
                ),
                "fresh fee": ref.replace(
                    "order.quote = source.quote",
                    "order.quote = source.quote\n            if not order.spent: order.spent = source.spent",
                ),
            },
        )
    if case != 10:
        raise ValueError(case)
    ref = advanced.REFERENCE
    probe = (
        advanced.PROBE
        + """
same = Ledger()
assert replay(same,[delivery("r1","east","1","evt",1,3),delivery("r2","east","2","evt",1,4)]) == 2
"""
    )
    return (
        "service/ledger.py",
        probe,
        {
            "reference": ref,
            "last revision": ref.replace(
                "max((r.revision for r in rows), default=0)",
                "list(rows)[-1].revision if rows else 0",
            ),
            "receipt": ref.replace("event.event_id", "receipt"),
            "workspace": ref.replace(
                "(event.workspace, event.job)", "event.job"
            ).replace("(workspace, job)", "job"),
            "omit job": ref.replace(
                "if event.event_id in events:",
                "if any(w==event.workspace and event.event_id in items for (w,j),items in self.events.items()):",
            ),
        },
    )


def probe(case, tests):
    base = {
        k: v.decode()
        for k, v in snapshot(case).items()
        if k.endswith(".py") and k != "check.py"
    }
    name, control, versions = variants(case)
    detected = {}
    for label, source in versions.items():
        files = {**base, name: source}
        results = []
        for script in (control, tests):
            result = grade.execute_files(files, script)
            if result["rc"] == 0:
                results.append(False)
            elif result["rc"] == 1 and (
                "AssertionError" in result["log"]
                or (
                    label == "extra provider"
                    and "StopIteration" in result["log"]
                    and "provider(route)" in result["log"]
                )
            ):
                results.append(True)
            else:
                raise ValueError((label, result["log"][-350:]))
        if results[0] != (label != "reference"):
            raise ValueError("invalid control " + label)
        if label == "reference":
            if results[1]:
                raise ValueError("tests fail reference")
        else:
            detected[label] = results[1]
    return detected


if __name__ == "__main__":
    print(probe(int(sys.argv[1]), Path(sys.argv[2]).read_text()))
