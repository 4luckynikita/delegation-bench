"""Run one selected prompt against a disposable task using the existing CLI harness."""

import os
from pathlib import Path
from types import SimpleNamespace
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import runner

case = int(sys.argv[1])
level = sys.argv[2]
goal, rules, work = runner.BRIEFS[case]
algorithm = {
    4: "On a cache hit copy just the quote. Include a test with a failed request, another order warming the same route and a retry without a provider call.",
    10: "Key rows by (workspace,job) and deduplicate by (workspace,job,event identity), ignoring transport receipts. Accumulate each distinct delta, taking the max revision.",
}
steps = {
    "scope": [goal, work],
    "gates": [goal, work, rules],
    "algorithm": [goal, work, rules, algorithm[case]],
}
runner.prompt = lambda *_: "\n".join(steps[level])
runner.SAMPLING["fixed"] = {"temperature": 0}
raise SystemExit(
    runner.run(
        SimpleNamespace(
            harness="hermes",
            case=case,
            style=level,
            endpoint=os.environ["LAB_URL"],
            key_file=Path(os.environ["LAB_KEY_PATH"]),
            model=os.environ["LAB_MODEL"],
            max_output=8192,
            effort="low",
            sampling="fixed",
            guidance="default",
            thermal_host="",
        )
    )
)
