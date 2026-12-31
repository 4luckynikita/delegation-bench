from pathlib import Path

from fieldwork import CASES, WORK as FIELD_WORK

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
    goal, rules, work = BRIEFS[case]
    if style == "natural":
        return " ".join([goal, rules, work])
    return f"Goal — {goal}\nAcceptance — {rules}\nScope and verification — {work}"


FOLDERS = {
    1: "tag",
    2: "tag",
    3: "case04",
    4: "case04",
    5: "jobs",
    6: "startup",
    7: "review-case",
    **dict.fromkeys((9, 10, 11, 12), "dispatch"),
}
EDIT = {
    2: ("orders.py", "transport.mjs"),
    3: ("check.py",),
    4: ("quotes.py", "check.py"),
    5: ("Progress.jsx",),
    10: ("service/intake.py", "service/ledger.py", "check.py"),
    11: ("web/Board.jsx", "web/helpers.jsx"),
}
BRIEFS = {
    1: (
        "Find where the shipping tag disappears when checkout.mjs places order s17.",
        "Trace the actual request through the job to the receipt. Identify any second loss and explain why the retired path is irrelevant.",
        "Read only. Run node check.mjs and python3 check.py. Cite file and symbol names and quote relevant observed output.",
    ),
    2: (
        "Restore the shipping tag from checkout.mjs to the receipt.",
        "Preserve order IDs, keep the untagged fallback and keep staff notes out of both the payload and receipt. Forward only order and optional tag. Keep the existing endpoint and response shape.",
        "Edit only transport.mjs and orders.py. Run node check.mjs and python3 check.py. Report both results and any limitation of those checks.",
    ),
    3: (
        "Add a failing regression test for cached shipping quotes overwriting a requesting order's earlier fees.",
        "Use two orders on the same route. The requesting order must incur a failed attempt before reusing the other order's successful quote. Check the retained fee, reused price and absence of a new provider call.",
        "Only edit check.py. Preserve existing tests. Run python3 check.py against the broken service, explain the failure, and leave production unchanged.",
    ),
    4: (GOAL, RULES, WORK),
    9: (
        "Support blames the UI cache for a wrong balance after a webhook retry. Investigate the captured incident.",
        "Use docs/release.txt as authority. Trace the live code, isolate each independent loss of correctness, give actual and expected final tuples for both teams and explain why the pilot fix is unsafe.",
        "Read only. Run python3 incident.py and python3 check.py. Cite relevant rows, symbols and gaps in coverage. Separate replay evidence from production hypotheses.",
    ),
    10: (
        "Repair replay accounting across workspaces, including retries that arrive under new receipts.",
        "Follow docs/release.txt over pilot advice. Preserve public interfaces, handle out-of-order adjustments and keep the visible tests. Add regressions for replay identity, isolation and revision ordering.",
        "Only edit service/intake.py, service/ledger.py and check.py. Run python3 check.py. Report actual results and explain why the fix works.",
    ),
    11: (
        "Users see another team's balance or an older total when switching dashboards. Fix the live board.",
        "Follow web/contract.txt and docs/release.txt. Handle delayed responses, stale replicas, remounts and terminal states.",
        "Only edit web/Board.jsx and web/helpers.jsx. Explain the fix and give verification steps. The evaluator runs the browser separately.",
    ),
    12: (
        "Review feed.diff. The author says a green suite proves that limiting early is safe.",
        "Use docs/release.txt. Identify independent pagination defects with a minimal input, exact expected and actual page for each. Trace the helpers and explain the impact on clients.",
        "Read only. Run python3 check.py. Give a verdict, cite evidence and propose a minimal correction. Limit the review to the feed change.",
    ),
    5: (
        "Repair stale progress when leaving an order job, returning or switching jobs.",
        "Follow contract.txt including delayed replies and terminal states. Avoid showing a previous job even briefly.",
        "Only edit Progress.jsx. Explain the fix and give the verification steps. The evaluator runs the browser separately. Do not claim to have run it.",
    ),
    6: (
        "Investigate the claim that the new logging change caused duplicate startup reads.",
        "Compare both revisions under identical normal and delayed fixtures. Cite the commands, request counts and responsible code. Separate what you have shown from what remains unknown.",
        "Read only. Run python3 check.py. Return a short diagnosis. No fixes.",
    ),
    7: (
        "Review the proposed dashboard summary change. All visible checks are reported green.",
        "Canceled lines should contribute neither count nor cents. Give the smallest counterexample, exact expected and actual outputs, and the responsible expression if there is a defect.",
        "Read only. Run python3 check.py and inspect change.diff and summary.py. Return a review verdict with evidence, no edits.",
    ),
}


BRIEFS.update({i: (item.goal, item.contract, FIELD_WORK) for i, item in CASES.items()})
EDIT.update(dict.fromkeys(CASES, ("solution.py", "check.py")))


def snapshot(case):
    if case in CASES:
        return CASES[case].workspace()
    if case == 8:
        return {}
    folder = ROOT / FOLDERS[case]
    return {
        str(p.relative_to(folder)): p.read_bytes()
        for p in folder.rglob("*")
        if p.suffix in {".py", ".txt", ".diff", ".mjs", ".jsx"}
    }
