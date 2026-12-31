"""Create unlabeled packets or record a human decision against one packet."""

import argparse
import hashlib
import json
import random
import re
import secrets
from pathlib import Path
from fieldwork import CASES
from prompts import ROOT, snapshot

RUNS = ROOT / "runs"


def evidence(run):
    report = json.loads((run / "report.json").read_text())
    if report["case"] not in CASES and report["status"] != "needs_review":
        raise ValueError(f"{run.name} did not pass mechanical checks")
    pieces = [(run / "prompt.txt").read_text(), (run / "answer.txt").read_text()]
    if report["case"] in CASES:
        details = {
            k: report.get(k) for k in ("reason", "exit_code", "tools", "unexpected")
        }
        details["status"] = report["status"].split(":", 1)[0]
        details["finishes"] = [c.get("finish") for c in report.get("calls", [])]
        pieces.append(json.dumps(details))
    if report["case"] != 8:
        if "snapshot_sha256" in report:
            raw = (run / "snapshot.json").read_bytes()
            if hashlib.sha256(raw).hexdigest() != report["snapshot_sha256"]:
                raise ValueError("Snapshot mismatch")
            files = json.loads(raw)
        else:
            files = {k: v.decode() for k, v in snapshot(report["case"]).items()}
        pieces.extend(
            f"Original {name}\n{data}" for name, data in sorted(files.items())
        )
        if (run / "changes.diff").exists():
            pieces.append((run / "changes.diff").read_text())
        pieces.append(json.dumps(report.get("checks", {}), indent=2))
        denied = run / "denied.jsonl"
        if denied.exists():
            pieces.append("Denied requests\n" + denied.read_text())
        for line in (run / "events.jsonl").read_text().splitlines():
            if not line.startswith("{"):
                continue
            event = json.loads(line)
            if event["type"] == "tool_use":
                call = event.get("part", event)
                state = call.get("state", call)
                command = state.get("input", {}).get("command")
                if state.get("status") == "error":
                    pieces.append(
                        "Tool error "
                        + str(state.get("input"))
                        + " "
                        + str(state.get("error", ""))[:180]
                    )
                if command:
                    pieces.append(
                        "Command " + command + "\n" + str(state.get("output", ""))
                    )
            if event["type"] == "tool_result" and (
                event.get("name") == "terminal"
                or (report["case"] in CASES and event.get("is_error"))
            ):
                pieces.append(str(event.get("output")))
    return re.sub(r"/private/tmp/[^/\s]+/", "<temp>/", "\n\n".join(pieces))


def packet(runs):
    order = list(runs)
    random.SystemRandom().shuffle(order)
    bundle = RUNS / ("batch-" + secrets.token_hex(4))
    folder = bundle / "packets"
    answers = [evidence(run) for run in order]
    folder.mkdir(parents=True)
    mapping = {}
    for i, answer in enumerate(answers, 1):
        (folder / f"{i}.txt").write_text(answer)
        mapping[str(i)] = order[i - 1].name
    (bundle / "key.json").write_text(json.dumps(mapping))
    return bundle


def decide(bundle, label, verdict, reason):
    if not reason.strip():
        raise ValueError("Evidence required")
    run = RUNS / json.loads((bundle / "key.json").read_text())[label]
    with (run / "decision.json").open("x") as f:
        json.dump(dict(verdict=verdict, reason=reason), f, indent=2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="action", required=True)
    pack = sub.add_parser("pack")
    pack.add_argument("runs", nargs="+", type=Path)
    mark = sub.add_parser("mark")
    mark.add_argument("batch", type=Path)
    mark.add_argument("label")
    mark.add_argument("verdict", choices=["accept", "reject", "inconclusive"])
    mark.add_argument("reason")
    args = parser.parse_args()
    if args.action == "pack":
        print(packet(args.runs))
    else:
        decide(args.batch, args.label, args.verdict, args.reason)
