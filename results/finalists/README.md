# Three finalists on Hermes

**Baseline in progress.** The first attempt produced a complete submission with telemetry. No verdicts yet. The [selective retries](../hermes-80/retry-8192.md) left a question open. Which worker produces the most correct, ready-to-use results if every assignment gets the same response budget?

## Plan recorded before judging

1. Run all 48 combinations of Nano, Muse and Flash, cases 8, 6, 9, 2, 10, 3, 12 and 11, and natural or structured prompts. Alternate styles within each block and reverse them on pass two. Use [the original fixtures](https://github.com/4luckynikita/delegation-bench/tree/5d0f862) with 8,192 output tokens per call, low requested effort, a 65,536-token worker window, 20 calls, 30 proposed tools and 600 seconds. Start fresh for every attempt. Count failures.
2. Screen inference settings on difficult cases. Examine sampling, reasoning and output limits before combining changes. Stop testing a setting if unsupported or clearly unhelpful. Check acceleration and memory settings against the installed runtime. Avoid trading correctness for speed.
3. Test prompt variants under the selected inference settings. Keep the same requirements and permissions. Compare evidence quality and missing checks as well as mechanical passes.
4. Repeat the 48 assignments with the selected profiles. Keep the natural and structured user requests paired with baseline. Report improvements and regressions. These exercises inform tuning. Independent validation requires unseen tasks.

The two screening rounds have a ceiling of 75 attempts each. The whole study is bounded at 246 scored attempts. Preserve incomplete runs. Pause after repeated infrastructure faults. Each stage informs the next.

Use the [existing review rules](../hermes-80/README.md) for both full rounds. Codex, Claude Opus and Gemini Neon review randomized submissions. Check disputed findings against source and run evidence. Prioritize correct submissions and low cleanup. Report throughput separately. Include the extra dashboard collision scenario in both rounds.

## Setup

Hermes 1.1.2 on a separate Mac uses the oMLX API over wired Ethernet on a 128 GiB M3 Max. The [checkpoint labels](../hermes-80/README.md) are unchanged. Nano and Flash have MTP configured, Muse has DFlash configured. Server limits can exceed the worker window. Only one target runs at once.

The server was cleaned and both fans now use a 40–90 °C ramp, with GPU cluster average on the left and CPU core average on the right. Compare matched tasks and report thermal pressure alongside sensor peaks. Hardware, networking and response limits changed together, so historical differences cannot isolate the effect of cleaning.

Only aggregate results, sanitized settings and per-attempt metrics belong here. Keep credentials, machine addresses, raw sessions and transcripts private.
