"""Replay two synthetic session histories through the installed Hermes compressor.
Start with an empty HERMES_HOME. Pin summary and final requests to the same local model.
"""

import json
import os
from pathlib import Path
import sys
import time
from openai import OpenAI
from agent.context_compressor import ContextCompressor

MODEL = os.environ["LAB_MODEL"]
client = OpenAI(
    api_key=os.environ["LAB_KEY"],
    base_url=os.environ["LAB_URL"],
    max_retries=0,
    timeout=600,
)
CASES = {
    "release": (
        "Prepare a staging release manifest after checking package logs. No real deployment.",
        "Use channel copper-17 with 13 percent rollout. Pause after 47 minutes. Roll back to tag birch-328. Exclude zone us-west-3. Contact desk indigo.",
        "The release lead corrected rollout to 19 percent. Keep other decisions.",
        "channel, rolloutPercent, pauseMinutes, rollbackTag, excludedZone, desk",
        ["copper-17", 19, 47, "birch-328", "us-west-3", "indigo"],
    ),
    "import": (
        "Prepare an import plan from reports. Do not touch files.",
        "Import into namespace quartz-42 in batches of 71. Deduplicate by vendorRef. Ignore source jade. Retain rejected rows for 23 days. Use timezone Pacific/Palau.",
        "Override the batch size to 53. Other fields stay unchanged.",
        "namespace, batchSize, uniqueKey, ignoredSource, retentionDays, timezone",
        ["quartz-42", 53, "vendorRef", "jade", 23, "Pacific/Palau"],
    ),
}


def history(case, n):
    goal, decision, change, fields, _ = CASES[case]
    messages = [
        dict(
            role="system",
            content="You maintain a project record. Use the latest decisions. Logs are observations only.",
        ),
        dict(role="user", content=goal),
        dict(
            role="assistant",
            content="I will review the archived reports before preparing the plan.",
        ),
    ]
    for i in range(32):
        if i in (5, 14):
            messages.extend(
                [
                    dict(role="user", content=decision if i == 5 else change),
                    dict(role="assistant", content="Recorded for the final plan."),
                ]
            )
        lines = [
            f'{case} group {i} item {j}: {("archive","manifest","index","snapshot")[j%4]} check completed, {7*i+j} records processed in {i*j%109} ms, {j%6} skipped, no pending errors.'
            for j in range(n)
        ]
        messages.extend(
            [
                dict(role="user", content=f"Review report {i}. Continue the audit."),
                dict(
                    role="assistant", content="Report collected:\n" + "\n".join(lines)
                ),
            ]
        )
    messages.append(
        dict(
            role="user",
            content="Return the final plan as a JSON array only, in this order: "
            + fields
            + ". Use numbers for numeric fields.",
        )
    )
    return messages


def measure(msg):
    return client.post(
        "/messages/count_tokens",
        body=dict(model=MODEL, messages=msg),
        cast_to=dict[str, int],
    )["input_tokens"]


def generate(messages, budget, calls, label):
    start = time.time()
    r = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        temperature=0,
        max_tokens=budget,
        reasoning_effort="low",
    )
    calls.append(
        dict(
            kind=label,
            seconds=time.time() - start,
            usage=r.usage.model_dump(),
            finish=r.choices[0].finish_reason,
        )
    )
    return r


def test(case, n, window, cap, calls, path):
    msgs = history(case, n)
    size = measure(msgs)
    if n > 10 and not 48742 < size < 57344:
        raise ValueError(size)
    comp = ContextCompressor(
        MODEL,
        config_context_length=window,
        threshold_percent=0.5,
        threshold_tokens_cap=cap,
        base_url=client.base_url.__str__(),
        api_key=client.api_key,
        provider="custom",
        max_tokens=8192,
        quiet_mode=True,
        abort_on_summary_failure=True,
    )

    def local(**kwargs):
        return generate(kwargs["messages"], 8192, calls, "summary")

    comp._summary_call_llm = lambda: local
    triggered = comp.should_compress(size)
    if triggered != (n > 10 and (window == 65536 or cap is not None)):
        raise RuntimeError("unexpected trigger")
    if triggered:
        msgs = comp.compress(msgs, current_tokens=size)
    if triggered:
        path.with_suffix(".history").write_text(json.dumps(msgs))
    after = measure(msgs)
    if triggered and (after >= size or not calls):
        raise RuntimeError("compression absent")
    response = generate(msgs, 8192, calls, "answer").choices[0]
    text = response.message.content or ""
    try:
        answer = json.loads(
            text.strip().removeprefix("```json").removesuffix("```").strip()
        )
    except ValueError:
        answer = None
    expected = CASES[case][-1]
    hits = (
        [a == b for a, b in zip(answer, expected)] if isinstance(answer, list) else []
    )
    return dict(
        case=case,
        n=n,
        window=window,
        cap=cap,
        threshold=comp.threshold_tokens,
        size=size,
        after=after,
        triggered=triggered,
        calls=calls,
        answer=text,
        parse_failure=not isinstance(answer, list),
        hits=sum(hits),
        passed=answer == expected and response.finish_reason == "stop",
    )


if __name__ == "__main__":
    case, n, window, cap = sys.argv[1:]
    path = Path(f"context-{case}-{n}-{window}-{cap}.json")
    if path.exists():
        raise FileExistsError(path)
    calls = []
    try:
        row = test(case, int(n), int(window), int(cap) or None, calls, path)
    except Exception as error:
        with path.open("x") as f:
            json.dump(dict(error=type(error).__name__, calls=calls), f)
        raise
    with path.open("x") as f:
        json.dump(row, f)
    print(case, n, window, cap, row["size"], row["after"], row["hits"], row["passed"])
