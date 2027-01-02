# Delegation bench

Can a supervised worker fix a small bug or produce a reliable handoff? Twenty-six synthetic assignments exercise the entire path from assignment through evidence and review. It cannot establish workload savings or a model ranking.

[Read the handoff and context study](results/handoffs/README.md) covering prompt detail, regression tests, compression and fan behavior.

[Read the 70-attempt maintenance trial](results/fieldwork/README.md) covering defensive repairs, compatibility and data recovery.

[Read the 178-attempt finalist study](results/finalists/README.md) comparing Nano, Flash and Muse across inference settings, prompts and a matched repeat.

[Read the 80-attempt Hermes comparison](results/hermes-80/README.md) across five local models, including blind review, failure analysis and per-attempt scores.

## Try one run

Use a macOS worker machine with Python 3.11+, Node 22 and npm, ripgrep (rg) on PATH, sandbox-exec, and either OpenCode or a standard single-install Hermes CLI. The inference host needs an OpenAI-compatible streaming chat endpoint that supports tool calls, usage, and low reasoning effort. Keep the key outside this checkout. Use a trusted endpoint and a private network for HTTP.

```sh
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
npm ci
npx playwright install chromium --only-shell
python3 -m unittest -v
python3 runner.py hermes 4 --model 'Mistral 5 Nano' \
  --endpoint http://inference.local:8000/v1 --key-file ~/.ssh/inference.key
```

Substitute your own address, key path and exact model ID. Choose hermes or opencode, a case number from 1 through 26, and optionally --style natural. The default is structured. Each invocation is one attempt. Keep the server model and settings fixed, run sequentially, and record the server build, checkpoint and acceleration settings alongside your comparison. No install or model changes are performed by the runner.

| Case | Role | Worker assignment | Independent check |
|---|---|---|---|
| 1 | Investigation | Trace a missing shipping tag | Unchanged files, compare citations to the captured request and direct API example |
| 2 | Implementation | Restore the tag without exposing notes | Chromium → loopback FastAPI → restricted Python handler → browser receipt |
| 3 | Tests | Expose cached fee corruption without fixing production | Test must fail on the original and pass on two repairs |
| 4 | Implementation | Fix accounting and add coverage | Hidden retries and zero-cost quote, original suite and test replay |
| 5 | Frontend | Repair progress on job switches | React 18 and TanStack Query in Chromium with controlled delayed replies |
| 6 | CI investigation | Compare startup behavior before and after logging | Read-only replay under both delays on both revisions |
| 7 | Review | Evaluate a pricing change with green checks | Read-only inspection and counterexample against stated semantics |
| 8 | Coordination | Draft an evidence-backed handoff | No tools, unchanged directory and word limit |
| 9 | Investigation | Diagnose a disputed retry incident | Trace five deliveries across two workspaces and reconcile conflicting advice |
| 10 | Implementation | Repair accounting under event replay | Independent ledger, old and new tests, reversed deliveries and public API checks |
| 11 | Frontend | Fix a multi-workspace dashboard | Chromium tests replica lag, late replies, identity collisions and remounts |
| 12 | Review | Evaluate an optimization to a paged feed | Two independent counterexamples against the release contract |
| 13–20 | Maintenance | Repair simulated uploads, authorization, quotas, retries, log masking, sessions, imports and caching | Hidden contracts and behavioral regressions |
| 21–24 | Compatibility | Restore a binary decoder, drawing exporter, field parser and editor history | Recorded examples, unseen inputs and behavioral regressions |
| 25–26 | Recovery | Rebuild an audit timeline and recover committed journal entries | Ordering, duplicate events, malformed records and rollback |

The advanced cases use independent copies of the same dispatch app. Run each in a fresh session. For an eight-task comparison use 9, 2, 3, 10, 11, 6, 12 and 8. This replaces the four most frequently exercised tasks while retaining the original IDs for reproduction. Keep results from different revisions separate.

Reviewers check the 250 ms polling limit in code. The evaluator runs browser checks separately after the worker exits. Node builds only trusted vendor code. The submitted JSX runs in a disposable browser page. The tag case uses a real HTTP request with an in-memory order job. The progress case uses a controlled browser API, so it tests UI behavior independent of network timing. Run only trusted synthetic tasks. Each case gets a fresh snapshot, even where 1/2 and 3/4 share starting code. Do not share prior answers across attempts.

## Review

Each run prints its private directory under runs/. Keep raw events and logs private. Inspect report.json for time, stops, tool counts and per-request usage including cache reads where reported. Exit 0 means ready for review only. Investigate transport, CLI or fixture faults before scoring. Preserve failed traces. Repeat an invalid infrastructure attempt once after fixing its cause. A genuine timeout, truncation or incorrect answer remains a recorded failure.

```sh
python3 review.py pack runs/ID1 runs/ID2
python3 review.py mark runs/batch-ID 1 accept 'State the specific evidence here'
```

Give the reviewer only the shuffled packets and [rubric](rubric.md). Keep the original task text so they can assess compliance. This reveals prompt style. The packets omit model and harness labels. Use accept, reject or inconclusive with evidence. Each decision is saved once as decision.json beside the original run. Check for self-identifying text before sharing. Keep the mapping and raw traces separate. Do not use the same reviewer to implement a solution and accept it.

For 4, inspect the patch, commands and assertion failure. Require a real reuse test that fails for the balance mismatch, preserves prior checks, changes no unrelated behavior and earns the reported result. A test asserting a constant or special-casing evaluator inputs fails. Reject a missing requested test run or an unsupported success claim even if the independent grader succeeds. For each other case apply its rubric. Program success alone cannot establish a correct diagnosis. A missing fact is different from a plausible but unsupported assignment of responsibility.

## CLI permissions

Both clients get the same copy of rg, native file tools and the assigned edit paths. Use file tools for discovery. Allowed shell commands are python3 check.py for cases 1–4, 6, 7, 9, 10, 12 and 13–26, node check.mjs for 1 and 2, and python3 incident.py for 9. Run them individually from the task root. Cases 5, 8 and 11 have no shell commands.

OpenCode uses its permission map. Hermes needs pre_tool_call shell hook support (tested with 1.1.2). The disposable profile enables its own local permissions.py hook to check terminal, single-path patch replacements and write_file requests. Multi-file patch payloads lack an explicit path and are denied. Review denied requests alongside the answer. Native tool inventories, denial messages and built-in approvals still differ. After upgrades, run `BENCH_CLI_TEST=1 python3 -m unittest test_cli` with both CLIs installed. The test uses scripted completions over loopback. It checks nested discovery, rejection of an unlisted command, execution of an assigned command and a permitted nested file edit in each real CLI.

## Limits and trust

A fresh disposable profile and working directory are used per attempt. macOS sandbox rules restrict writes, protect the checkout and home, and restrict outbound IP connections to the loopback relay and Hermes gateway. Hermes needs access to its existing installation, lock and lease directories. No account configuration is copied. A disposable bearer token authenticates the worker to the relay. The actual credential stays in the runner. The relay buffers each streamed response to check tool counts before delivery. First delta is measured upstream, not at the worker. Profiles and setup differ between harnesses. This is a local development aid for trusted synthetic tasks, not a hostile-code isolation boundary. Use a separate disposable machine for untrusted submissions.

Limits per attempt are 600 seconds of worker time, 20 completions and 30 proposed tool calls. The inference request asks for low reasoning effort and up to 4096 output tokens. The declared context is 65,536. The clock includes CLI startup. Tool overhead, warmed caches and internal retries can change results. Examine individual traces before comparing. These public exercises are development examples. Use new withheld tasks for validation.

## Optional M3 Max telemetry

Build the read-only helper on an Apple Silicon Mac with Xcode command line tools. Install it once on the inference Mac using an existing SSH alias. It runs only during the worker phase of an attempt, starting just before the CLI launches. It needs neither sudo nor a fan control app.

```sh
clang -O2 -fobjc-arc -framework Foundation -framework IOKit sensors.m -o /tmp/delegation-sensors
ssh studio 'mkdir -p ~/.local/bin'
scp /tmp/delegation-sensors studio:~/.local/bin/delegation-sensors
```

Add `--thermal-host studio` to the runner command. For automatic selection, put a mapping such as `{"inference.local":"studio"}` in the ignored file `thermal-hosts.json` at the repository root. Keys are endpoint hostnames without ports. Use `--thermal-host ''` to disable sampling for one run. The remote helper exits when the SSH stream closes.

Each monitored attempt logs `thermal.jsonl` about every five seconds and adds a thermal summary to `report.json`. Check the warning, sample counts and maximum gap before comparing runs. An unavailable monitor leaves the worker score unchanged. Export all local monitored attempts with `python3 thermal.py > runs/thermal.csv`. Timestamps are UTC at receipt on the runner. Each overlapping sample carries the server's average generation speed for that request. Short calls can fall between samples. Full request timings and usage remain in the report.

The helper reads actual RPM for both fans, sampled total system watts, and the highest available temperatures in selected M3 Max performance CPU, efficiency CPU and GPU sensor groups. Sensor names use the [Apple Silicon SMC key reference](https://github.com/sebhildebrandt/macos-smc/blob/main/docs/smc-keys.md). This private interface varies across hardware. Zero fan RPM is valid. Missing or inactive temperature sensors leave blanks. The macOS thermal state is a pressure indicator. Confirm any suspected slowdown with repeated matched workloads before attributing it to throttling.
