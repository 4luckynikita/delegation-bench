# How much direction helps a local worker?

[Follow-up on output limits, compression and reasoning effort](budgets.md) · [Request results](budget-results.csv)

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

## Did it carry over to Hermes?

[Six CLI runs](transfer.csv) used isolated workspaces with the same Nano alias and an 8,192 output budget per call. Each scope prompt included edit boundaries and test instructions. Gates added the behavioral contract. Algorithm gave a strategy and, on task 4, a concrete test scenario. That last change combines two kinds of help. The cases were existing repository fixtures outside the six function ports. They had been used in earlier benchmarks.

Every patch passed the hidden behavior checks and the original and submitted suites. Every submitted suite failed against the original broken code and passed on a reference implementation. The harness labels that state `needs_review`. It means the candidate reached review. Nothing was merged into an application.

After seeing that result I checked whether each submitted suite could detect four individual regressions. The [probe](coverage_probe.py) checks each modified implementation against a separate control before running the submitted tests. This is exploratory. The eight faults are specific examples, not a general coverage percentage.

| Actual Hermes assignment | Scope | Gates | Algorithm |
|---|---:|---:|---:|
| Quote retry fees, faults detected | 1/4 | 4/4 | 4/4 |
| Webhook accounting, faults detected | 2/4 | 3/4 | 4/4 |
| Combined worker time | 152 s | 119 s | 79 s |
| Combined tool calls | 28 | 23 | 18 |

On quotes, all three workers removed the same erroneous fee copy. The scope test missed an extra provider call, a second charge on retry and a fee incorrectly given to a fresh order. On webhooks, all three recognized that event identity is independent of delivery receipts. Only the algorithm test caught accidental deduplication across jobs within one workspace. Its fixture also gave a retry different values for an immutable event. That fixture needs correction even though the implementation passed. The scope test named ordering but never applied a distinct older revision last.

A blind Claude Code inspection of the six diffs found the same gaps in the scope submissions. The independent reviewer did not run the tests. Codex ran the probes separately. For vetted lab submissions only, pass a case number and the reviewed check.py file to coverage_probe.py using the repository Python environment.

## When a larger window helped

[Per-run measurements](recall.csv) use the same local model for summaries and answers. Each synthetic history includes a correction to an earlier decision. The documents are repetitive reports generated for this experiment. Each condition ran once. The server was warm, repeated prefixes could be cached and durations combine model calls. These are observations about the tested histories, not a recommended threshold for every agent.

**Component replay.** With 8,192 tokens explicitly reserved for output, the installed compressor triggered at 48,742 for the 65,536 window and 92,160 for 131,072. A 25% preference had the same effective trigger as 50% at the larger window. We used an explicit 48,742-token cap for a timing control. All three short controls returned six of six fields in order.

| About 51,700 input tokens | Smaller window | Larger window | Larger with early trigger |
|---|---|---|---|
| Release | Summary cut off | Six correct, wrong shape | Summary cut off |
| Import | Six correct after summary | Six correct | Summary cut off |

For import, successful compression reduced the prompt to 15,098 tokens. Summarizing and then answering took 147.5 s, compared with 64.2 s for the direct answer. Different histories and single trials make this an illustration of cost. A larger window can itself cost more to process.

**Scoring.** The original strict scorer expected an array of six ordered values. A release answer returned a one-element array holding a keyed object. The supplementary recall check accepts the same six exact keys, types and values by name. A format miss remains a strict failure. The request did not explicitly forbid objects. A rejected summary gets no recall score. The experiment stops at that failure instead of simulating every recovery path of an interactive agent. A truncated summary is evidence about the output budget. It does not demonstrate forgotten facts in a completed summary.

**Profile check.** Two disposable agent instances used the local provider settings with matching main and provider context lengths. The 8,192-token output limit was set in the provider request body, without an explicit compressor reservation. The installed agent triggered at 55,705 and 98,304. The 50% preference alone does not predict those values. The compressor applies a minimum percentage below 512,000 and a minimum token policy relative to usable input. The larger window is a client change within the server's existing ceiling.

A second release history had 56,333 tokens. A loopback recorder passed the agent’s streaming summary request to the local server. The smaller profile reached its 8,192-token output limit with 8,191 reasoning tokens. Hermes retained the original history. We recorded the summary failure without asking for a final answer. The larger profile did not trigger compression. Final answers use a direct call on the resulting history, so these are profile and compressor checks, not end-to-end conversations.

The larger profile returned all six values in order in 76.2 seconds. Its smaller counterpart spent 159.1 seconds on the failed summary alone. The follow-up used the installed agent's compressor with a temporary provider configuration and a loopback streaming relay. The public component script covers the first nine runs. The last two are a separate local validation, with results only. The observed benefit was avoiding a fragile compression step at this history length. A longer session can still reach the same failure later. These data give no basis to recommend 256K or to claim a general coding improvement.
