# How much direction helps a local worker?

## Protocol

Six small JavaScript ports of past maintenance problems isolate how much information travels in a handoff. They cover a display migration, reduced motion, a shared clock, copied media, deferred cleanup and a slider. The first two problems informed the design. Four more broaden coverage. The functions use synthetic inputs and expose none of the original application files.

Each worker gets the same broken function and output format. Each step adds information to the prior request. Symptom describes the issue, scope names the relevant interface, gates specify behavior, algorithm supplies a strategy and mechanical gives near-complete instructions. The scorer checks the same contract every time. A miss on an unstated requirement measures ambiguity in the handoff. The mechanical condition measures transcription. Neither directly measures engineering time saved.

The primary screen uses 30 fresh calls, one per cell, with fixed ordering balanced across passes, 8,192 output tokens, low effort and requested temperature zero. Two separate repository tasks use the actual Hermes CLI with the existing isolated runner, including its tool limits and grading. Stop on infrastructure failure and inspect it before resuming. Do not pool these units.

A separate component test replays synthetic histories through the installed Hermes compressor. Decisions and corrections appear in the middle of the history. The final answer requires six values in order. Compare a 65,536-token window, a 131,072-token window and that larger window with the smaller window’s measured trigger cap. Use the same local target for summary and answer. This isolates recall through compression, with no tools, persistent memory or personal chats. The sample is too small to estimate typical failure rates.

## Reproduction on macOS

Use a private empty working directory outside the checkout. Set SUITE to the absolute path of this folder. Set LAB_URL to the OpenAI-compatible base URL including /v1, LAB_MODEL to the served model and LAB_KEY to a credential supplied privately. Keep all generated files private.

```sh
swiftc "$SUITE/eval.swift" -o jsrun
python3 "$SUITE/check.py"
python3 "$SUITE/run.py"
```

Use only trusted lab outputs. The test process has a timeout and a plain JavaScriptCore context without host bindings. It is not a hardened sandbox. The scoring script is also the positive and negative control. The runner keeps each raw response before scoring and rejects a changed request on resume. Review transport failures before explicitly setting ACCEPT_FAILED=yes to retain those failures and proceed.

For CLI trials follow the repository setup, set LAB_KEY_PATH to the local key file, unset LAB_KEY, and run `python3 "$SUITE/transfer.py" 4 gates`. The wrapper also accepts task 10 and scope or algorithm. For the context test use the Hermes Python environment with the agent source on PYTHONPATH, an empty disposable HERMES_HOME, and a server supporting /v1/messages/count_tokens. Example arguments are `context.py release 55 65536 0` (scenario, records per report, window and optional trigger cap). Recheck token counts and trigger behavior before using a different model or agent revision.

## First run

[Scored function calls](screen.csv) · [Cooling comparison](cooling.md) · [One-second thermal samples](thermal.csv)

| Handoff | Passed | Output tokens across six | Total response time |
|---|---:|---:|---:|
| Symptom | 1/6 | 21,706 | 296 s |
| Scope and interface | 1/6 | 20,726 | 280 s |
| Behavior and acceptance checks | 3/6 | 17,541 | 230 s |
| Algorithm | 6/6 | 7,016 | 86 s |
| Mechanical | 6/6 | 2,038 | 26 s |

The same Nano model ran sequentially. The slider passed at every level. Reduced motion and retirement passed at the behavior level. Display migration, shared-clock quantization and deletion planning first passed at the algorithm level. In the latter two, the worker rounded relative time and invented a requirement that the directory contain only one file. Three calls exhausted the output limit, two on motion and one on migration. One scope response treated a boolean as an iterable and threw. The other misses were behavior mismatches.

The read-only sampler expired during the first cleanup scope request. The runner resumed the 16 completed cells and restarted the interrupted request. The table includes only the 30 saved responses. Time is client wall time per response, excluding scoring, planning and the interrupted call. No edits were made to outputs before scoring.

For these small functions, the median algorithm handoff added 362 characters beyond the bare ticket, compared with 104 characters for the reference body. This is a proxy for instruction detail, not time spent thinking. The test author knew the historical fixes. Giving away the algorithm can make a model look fast while shifting much of the work to the person writing the ticket.
