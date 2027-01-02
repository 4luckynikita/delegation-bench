"""Black-box function checks. Run only on trusted lab responses, no JS host bindings."""

import itertools
import json
import math
import re
import subprocess
from pathlib import Path
from cases import CASES


def samples(case):
    if case == "motion":
        return [
            [2 * math.pi * i / 360, s]
            for s in (0, 0.25, 0.49, 0.5, 0.51, 0.75, 1)
            for i in range(361)
        ]
    if case == "migration":
        return [
            [
                dict(
                    version=v,
                    linked=linked,
                    **{"global": dict(id=9, zoom=2, crop=4, fit="fill", fill="red")},
                    screens=[
                        dict(id=i, zoom=1, crop=i, fit="fit", fill="blue", label=str(i))
                        for i in range(n)
                    ],
                )
            ]
            for v, linked, n in itertools.product([0, 1, 2], [False, True], [0, 2])
        ]
    if case == "clock":
        return list(
            itertools.product(
                [4.018, 4.024, 7.173], [0.013, 1], [0.5, 1, 1.8], [0, 24, 30]
            )
        )
    if case == "drag":
        return list(itertools.product([2, 3, 4, 5, 6], [False, True], [4], [0, 1]))
    if case == "retire":
        return [
            [{"a": "x", "b": "", "c": "z"}, d]
            for d in [
                {},
                {"a": "x", "c": "z", "other": "other"},
                {"a": "x", "b": "edited"},
                {"b": "", "c": "z"},
                {"c": "Z", "b": ""},
                {"b": "", "a": "x", "c": "z"},
            ]
        ]
    if case == "cleanup":
        return [
            [
                dict(dir="a", path=p),
                [dict(path=q, id="other")],
                ["a/x", "a/y", "abc/x", "a/deep/x"],
            ]
            for p, q in itertools.product(
                ["a/x", "a/deep/x", "abc/x", "a/missing"], ["a/x", "a/y"]
            )
        ]
    raise ValueError(case)


def run(source, inputs):
    body = (
        '"use strict";\n'
        + source
        + "\n;const inputs_="
        + json.dumps(inputs)
        + ";const outputs_=inputs_.map(args=>fix(...args));JSON.stringify([inputs_,outputs_])"
    )
    proc = subprocess.run(
        [str(Path("jsrun").resolve())],
        input=body,
        text=True,
        capture_output=True,
        timeout=4,
    )
    if proc.returncode:
        raise ValueError("JS exception")
    sent, answers = json.loads(proc.stdout)
    if sent != json.loads(json.dumps(inputs)):
        raise ValueError("mutated")
    return answers


def close(a, b):
    if isinstance(b, (int, float)) and not isinstance(b, bool):
        return type(a) in (int, float) and math.isclose(a, b, abs_tol=1e-8)
    return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def score(case, answer):
    if not answer:
        return "empty"
    match = re.fullmatch(r"```(?:javascript|js)?\s*(.*?)\s*```", answer.strip(), re.S)
    code = match[1] if match else answer.strip()
    if not re.match(r"function\s+fix\s*\(", code):
        return "format"
    inputs = samples(case)
    try:
        out = run(code, inputs)
        if len(out) != len(inputs):
            return "count"
        if case != "motion":
            ref = CASES[case][1].split("{", 1)[0] + "{" + CASES[case][-1] + "}"
            expected = run(ref, inputs)
            return "pass" if all(map(close, out, expected)) else "behavior"
        last = 0
        for i in range(0, len(out), 361):
            group = out[i : i + 361]
            if any(
                len(v) != 2
                or any(type(x) not in (float, int) for x in v)
                or abs(math.hypot(*v) - 1) > 1e-6
                for v in group
            ):
                return "unit"
            if math.dist(group[0], group[-1]) > 1e-6:
                return "seam"
            if max(map(math.dist, group, group[1:])) > 0.09:
                return "jump"
            if i == 0 and any(math.dist(v, [1, 0]) > 1e-6 for v in group):
                return "still"
            if i == len(out) - 361:
                if any(
                    math.dist(v, [math.cos(t), math.sin(t)]) > 1e-6
                    for v, (t, _) in zip(group, inputs[i:])
                ):
                    return "full"
            elif i:
                excursion = max(math.dist(v, [1, 0]) for v in group)
                if (
                    excursion <= last + 0.00001
                    or max(v[1] for v in group) - min(v[1] for v in group) < 0.1
                ):
                    return "excursion"
                last = excursion
        return "pass"
    except (
        ValueError,
        TypeError,
        IndexError,
        KeyError,
        OverflowError,
        subprocess.TimeoutExpired,
    ):
        return "invalid"


if __name__ == "__main__":
    for case, (_, src, *rest) in CASES.items():
        good = src.split("{", 1)[0] + "{" + rest[-1] + "}"
        print(case, score(case, src), score(case, good))
        assert score(case, src) != "pass" and score(case, good) == "pass"
