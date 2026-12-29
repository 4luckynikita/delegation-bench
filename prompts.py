from pathlib import Path

ROOT = Path(__file__).resolve().parent
GOAL = "Fix cached shipping quotes overwriting an order's own attempt fees."
RULES = (
    "Reuse a successful quote for the same route without another provider call. "
    "Each order should pay only its own provider fees, including failed attempts. "
    "Retrying a completed order must leave its balance unchanged."
)
WORK = (
    "Edit only quotes.py and check.py. Preserve the API and existing tests. "
    "Add a regression test for the original defect. Run python3 check.py. "
    "Report what changed and the actual test result."
)


def prompt(case, style):
    if case == 8:
        folder = ROOT / "case08"
        return (
            (folder / "records.txt").read_text()
            + "\n"
            + (folder / (style + ".txt")).read_text()
        )
    if style == "natural":
        return " ".join([GOAL, RULES, WORK])
    return f"Goal — {GOAL}\nAcceptance — {RULES}\nScope and verification — {WORK}"
