"""Run from a private directory with jsrun compiled there. Saves private outputs."""

from http.client import HTTPException
import json
import os
from pathlib import Path
import random
import time
import urllib.request
from cases import CASES, LEVELS, prompt
from check import score


def request(text):
    return dict(
        model=os.environ["LAB_MODEL"],
        messages=[dict(role="user", content=text)],
        temperature=0,
        max_tokens=8192,
        reasoning_effort="low",
    )


def ask(data):
    req = urllib.request.Request(
        os.environ["LAB_URL"].rstrip("/") + "/chat/completions",
        json.dumps(data).encode(),
        {
            "Content-Type": "application/json",
            "Authorization": "Bearer " + os.environ["LAB_KEY"],
        },
    )
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(
        req, timeout=400
    ) as response:
        return json.load(response)


def run():
    order = list(CASES)
    random.Random(21).shuffle(order)
    for i in range(5):
        for j, case in enumerate(order):
            level = (i + j) % 5
            text = prompt(case, level)
            path = Path(f"{case}-{level}.json")
            data = request(text)
            resuming = path.exists()
            if not resuming:
                start = time.time()
                try:
                    result = ask(data)
                except (OSError, ValueError, HTTPException) as e:
                    result = {"error": type(e).__name__}
                with path.open("x") as f:
                    json.dump(
                        dict(
                            start=start,
                            end=time.time(),
                            request=data,
                            level=LEVELS[level],
                            case=case,
                            result=result,
                        ),
                        f,
                    )
            saved = json.loads(path.read_text())
            if saved["request"] != data:
                raise ValueError("request changed")
            result = saved["result"]
            if "error" in result:
                outcome = result["error"]
            else:
                choice = result["choices"][0]
                outcome = (
                    score(case, choice["message"].get("content"))
                    if choice["finish_reason"] == "stop"
                    else choice["finish_reason"]
                )
            print(
                case,
                level,
                outcome,
                round(saved["end"] - saved["start"], 1),
                flush=True,
            )
            if "error" in result and not (
                resuming and os.environ.get("ACCEPT_FAILED") == "yes"
            ):
                raise RuntimeError("inspect transport error before proceeding")


if __name__ == "__main__":
    run()
