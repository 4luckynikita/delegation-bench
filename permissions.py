"""Hermes pre-tool hook, copied into the disposable profile."""

import json
from pathlib import Path
import sys


def allowed(event, task, commands, edits):
    task = task.resolve()
    tool = event["tool_name"]
    args = event["tool_input"]
    if tool == "terminal":
        return (
            args.get("command") in commands
            and not args.get("background")
            and (task / (args.get("workdir") or ".")).resolve() == task
        )
    if tool == "patch" and (
        "patch" in args or args.get("mode", "replace") != "replace"
    ):
        return False  # Only single-path replacements have an explicit target.
    if tool in {"patch", "write_file"}:
        return (task / (args.get("path") or "")).resolve() in {
            task / filename for filename in edits
        }
    return False


if __name__ == "__main__":
    policy = json.loads(Path(__file__).with_suffix(".json").read_text())
    event = json.load(sys.stdin)
    if not allowed(event, Path(policy["task"]), policy["commands"], policy["edits"]):
        # Hermes omits blocked actions from stream-json. Preserve the request for review.
        with Path(__file__).with_name("denied.jsonl").open("a") as log:
            print(
                json.dumps({"tool": event["tool_name"], "input": event["tool_input"]}),
                file=log,
            )
        print(
            "Outside benchmark permissions. Use assigned check commands, write_file or single-path replacements.",
            file=sys.stderr,
        )
        sys.exit(2)
