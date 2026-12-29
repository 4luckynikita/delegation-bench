# Delegation bench

Can a supervised worker fix a small bug or produce a reliable handoff? This pilot exercises the entire path from assignment through evidence and review. It cannot establish workload savings or a model ranking.

## Try one run

Use a macOS worker machine with Python 3.11+, sandbox-exec, and either OpenCode or a standard single-install Hermes CLI. The inference host needs an OpenAI-compatible streaming chat endpoint that supports tool calls, usage, and low reasoning effort. Keep the key outside this checkout. Use a trusted endpoint and a private network for HTTP.

```sh
python3 -m unittest -v
python3 runner.py hermes 4 --model 'Mistral 5 Nano' \
  --endpoint http://inference.local:8000/v1 --key-file ~/.ssh/inference.key
```

Substitute your own address, key path and exact model ID. Choose hermes or opencode, 4 or 8, and optionally --style natural. The default is structured. Each invocation is one attempt. Keep the server model and settings fixed, run sequentially, and record the server build, checkpoint and acceleration settings alongside your comparison. No install or model changes are performed by the runner.

- **4 · Cached quotes.** The worker gets only the contents of case04. The evaluator checks the balance after failed attempts, cache reuse, free quotes and retries. It reruns the original suite and submitted suite in fresh folders and requires the new test to distinguish the original from the reference repair.
- **8 · Morning handoff.** The worker receives only the record packet and one prompt in an empty directory. The relay withholds tools. Length, writes and tool use are mechanical checks. Evidence, ownership and approval are semantic checks in [the key](rubric.md).

## Review

Each run prints its private directory under runs/. Keep raw events and logs private. Inspect report.json for time, stops, tool counts and per-request usage including cache reads where reported. Exit 0 means ready for review only. Investigate transport, CLI or fixture faults before scoring. Preserve failed traces. Repeat an invalid infrastructure attempt once after fixing its cause. A genuine timeout, truncation or incorrect answer remains a recorded failure.

```sh
python3 review.py pack runs/ID1 runs/ID2
python3 review.py mark runs/batch-ID 1 accept 'State the specific evidence here'
```

Give the reviewer only the shuffled packets and rubric. Use accept, reject or inconclusive with evidence. Each decision is saved once as decision.json beside the original run. Check for self-identifying text before sharing. Keep the mapping and raw traces separate. Do not use the same reviewer to implement a solution and accept it.

For 4, inspect the patch, commands and assertion failure. Require a real reuse test that fails for the balance mismatch, preserves prior checks, changes no unrelated behavior and earns the reported result. A test asserting a constant or special-casing evaluator inputs fails. Reject a missing requested test run or an unsupported success claim even if the independent grader succeeds. For 8, require every rubric item. A missing fact is different from a plausible but unsupported assignment of responsibility.

## Limits and trust

A fresh disposable profile and working directory are used per attempt. macOS sandbox rules restrict writes, protect the checkout and home, and restrict outbound IP connections to the loopback relay and Hermes gateway. Hermes needs access to its existing installation, lock and lease directories. No account configuration is copied. A disposable bearer token authenticates the worker to the relay. The actual credential stays in the runner. The relay buffers each streamed response to check tool counts before delivery. First delta is measured upstream, not at the worker. Profiles and setup differ between harnesses. This is a local development aid for trusted synthetic tasks, not a hostile-code isolation boundary. Use a separate disposable machine for untrusted submissions.

Limits per attempt are 600 seconds of worker time, 20 completions and 30 proposed tool calls. The inference request asks for low reasoning effort and up to 4096 output tokens. The declared context is 65,536. The clock includes CLI startup. Tool overhead, warmed caches and internal retries can change results. Examine individual traces before comparing. These public exercises are development examples. Use new withheld tasks for validation.
