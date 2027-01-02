"""One budget replay. Keep the same header and input across caps. Save no reasoning text."""

import hashlib, json, sys, time, os
from pathlib import Path
from collections import Counter
from check import score
from cases import prompt
import context as ctx
from agent.context_compressor import ContextCompressor

CHAT = "My meeting moved from 09:20 to 10:05. The trip takes 35 minutes and I want to arrive 10 minutes early. In one sentence tell me when to leave and how much later that is than before."


def repetition(text):
    # Duplicate share of non-whitespace word sequences. Proxy, not a loop detector.
    words = (text or "").split()
    grams = Counter(tuple(words[i : i + 8]) for i in range(len(words) - 7))
    return round(1 - len(grams) / max(1, sum(grams.values())), 4) if grams else None


def replay(case, budget, effort, path):
    calls = []
    record = dict(
        case=case, budget=budget, effort=effort, calls=calls, start=time.time()
    )

    def complete(messages, cap, kind):
        fingerprint = hashlib.sha256(
            json.dumps(messages, sort_keys=True).encode()
        ).hexdigest()
        start = time.time()
        response = ctx.client.with_options(
            timeout=1500, max_retries=0
        ).chat.completions.create(
            model=ctx.MODEL,
            messages=messages,
            temperature=0,
            max_tokens=cap,
            reasoning_effort=effort,
        )
        c = response.choices[0]
        usage = response.usage.model_dump()
        reasoning = getattr(c.message, "reasoning_content", None)
        calls.append(
            dict(
                kind=kind,
                cap=cap,
                seconds=time.time() - start,
                input_hash=fingerprint,
                finish=c.finish_reason,
                usage=usage,
                repetition=repetition(reasoning),
                prefix=hashlib.sha256(reasoning[:2000].encode()).hexdigest()
                if reasoning
                else None,
            )
        )
        return response

    try:
        if case in ("release", "import"):
            # Preserve compression policy, vary the summary call only. Answer budget stays fixed.
            messages = ctx.history(case, 55)
            size = ctx.measure(messages)
            comp = ContextCompressor(
                ctx.MODEL,
                config_context_length=65536,
                threshold_percent=0.5,
                base_url=str(ctx.client.base_url),
                api_key=ctx.client.api_key,
                provider="custom",
                max_tokens=8192,
                quiet_mode=True,
                abort_on_summary_failure=True,
            )

            def summary(**kw):
                if calls:
                    raise RuntimeError("extra summary attempt")
                return complete(kw["messages"], budget, "summary")

            comp._summary_call_llm = lambda: summary
            assert comp.should_compress(size)
            remaining = comp.compress(messages, current_tokens=size)
            record["after"] = ctx.measure(remaining)
            if (
                len(calls) != 1
                or calls[0]["finish"] != "stop"
                or record["after"] >= size
            ):
                record["status"] = "summary failed"
                return
            path.with_suffix(".history").write_text(json.dumps(remaining))
            c = complete(remaining, 8192, "answer").choices[0]
            record["answer"] = c.message.content
            try:
                got = json.loads(
                    (c.message.content or "")
                    .strip()
                    .removeprefix("```json")
                    .removesuffix("```")
                    .strip()
                )
            except ValueError:
                got = None
            record["status"] = (
                "pass"
                if c.finish_reason == "stop" and got == ctx.CASES[case][-1]
                else "check recall"
            )
        else:
            if case == "chat":
                text = CHAT
            elif case == "swift":
                text = Path(os.environ["SWIFT_TICKET"]).read_text()
            else:
                task, level = case.split("-")
                text = prompt(task, int(level))
            c = complete([dict(role="user", content=text)], budget, case).choices[0]
            record["answer"] = c.message.content
            record["status"] = (
                c.finish_reason
                if c.finish_reason != "stop"
                else (
                    "inspect"
                    if case in ("chat", "swift")
                    else score(task, c.message.content)
                )
            )
    except Exception as err:
        record["error"] = type(err).__name__
        raise
    finally:
        record["end"] = time.time()
        with path.open("x") as f:
            json.dump(record, f)
        print(
            case,
            budget,
            effort,
            record.get("status"),
            [
                (c["usage"]["completion_tokens"], c["finish"], c["repetition"])
                for c in calls
            ],
            flush=True,
        )


if __name__ == "__main__":
    case, budget, effort, label = sys.argv[1:]
    path = Path(f"{case}-{budget}-{effort}-{label}.json")
    if path.exists():
        raise FileExistsError(path)
    replay(case, int(budget), effort, path)
