# Hermes worker benchmark · 80 attempts

[Follow-up at 8,192 tokens](retry-8192.md) revisits all 11 length stops. The original results below are unchanged.

**Muse was the fastest way to get useful work. Flash tied it on useful results. Nano produced the most work ready to accept immediately.** All three judges ranked Muse first and Flash second on mean weighted score. With only eight distinct tasks, the gap between those two is too small to pick a universal winner.

| Worker | Ready A | Minor edits B | Major edits C | No submission R | Useful / 16 | Mean / 100 | Median seconds | Useful / worker hour | Decode tokens/s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Muse | 8 | 5 | 3 | 0 | 13 | 88.6 | 82 | 34.4 | 47.7 |
| Flash | 9 | 4 | 2 | 1 | 13 | 86.8 | 91 | 22.9 | 67.0 |
| Nano | 10 | 2 | 0 | 4 | 12 | 71.6 | 63 | 20.8 | 69.4 |
| Qwen4 | 6 | 2 | 3 | 5 | 8 | 58.6 | 86 | 17.6 | 105.0 |
| 27B | 5 | 3 | 1 | 7 | 8 | 48.2 | 563 | 4.6 | 32.2 |

Muse generated 32,664 tokens across all attempts. Flash used 111,932 and Nano used 120,924. This explains much of Muse’s throughput advantage despite slower decoding. Nano averaged 95.4 on its 12 completed submissions, but losing four attempts matters for unattended work.

**The first follow-up should test the response cap.** All 11 incomplete runs ended with a length stop at exactly 4,096 generated tokens on the final call, including all four Nano failures. This was a per-response limit, separate from the context window. The CSV marks it with `hit_length`. Repeat those 11 at 8,192 with the other limits unchanged and report them as a separate diagnostic. To compare models under new settings, use matched runs including previous successes.

## Where supervision mattered

Each cell gives the natural prompt verdict first and the structured prompt verdict second.

| Assignment | Muse | Flash | Nano | Qwen4 | 27B |
|---|---|---|---|---|---|
| 2 · Shipping tag repair | AA | AA | AA | AA | AA |
| 3 · Regression test | AA | AA | AA | BB | AA |
| 6 · CI investigation | AA | AA | AA | AA | CB |
| 8 · Project handoff | BA | CB | BB | CC | BB |
| 9 · Retry investigation | CA | BR | RR | RR | RR |
| 10 · Replay repair | BB | BA | AA | RR | RR |
| 11 · Dashboard | CC | CB | RA | CR | RR |
| 12 · Feed review | BB | AA | RA | AA | RA |

- Start with bounded fixes, regression tests and CI diagnosis. Together these yielded 29 useful results in 30 attempts, including 26 ready as submitted.
- Keep a reviewer on cross-workspace changes and incident diagnosis. Only two of ten attempts in each of cases 9 and 11 were useful.
- Only Muse’s structured handoff was ready as written. This task tested a short evidence summary. It did not exercise live scheduling, browser control or worker orchestration.
- Structured prompts yielded 30/40 useful results versus 24/40 for natural prompts. On matched pairs, seven improved, one regressed and 32 stayed on the same side of the useful threshold. Ready results rose from 16 to 22. Use structure as a starting default. These are single trials on repeated tasks.

## How to read the results

[Per-attempt scores and telemetry](scores.csv) cover five checkpoints, [eight assignments](../../README.md) and two prompt styles at [revision 5d0f862](https://github.com/4luckynikita/delegation-bench/tree/5d0f862). Each combination ran once in a fresh workspace. The second pass reversed the prompt style for each assignment. Models ran sequentially in blocks with a warm server, so cache, run order and temperature can affect speed.

Hermes Agent 1.1.2 ran on a separate Mac and called oMLX 0.8.9 on a 128 GiB M3 Max over the LAN. One target was loaded at a time. Muse was configured for DFlash, the others for MTP, with SSD PLE offload enabled for Flash. These settings were not independently varied. The worker had a 65,536-token window, low reasoning effort, up to 4,096 output tokens per response, 20 model calls, 30 proposed tools and 600 seconds per attempt. These are end-to-end results for this configuration.

| Label | Checkpoint |
|---|---|
| Nano | NemoChonk-Nano-95B-A7B-Preview-oQ4e-mtp |
| Qwen4 | Qwen4-35B-A3B-oQ8e-mtp |
| Muse | Muse-Glimmer-1.5-30B-oQ6e-MLX-6bit |
| 27B | Qwen3.8-27B-oQ8e-mtp |
| Flash | Qwen3.8-Flash-Next-oQ4e-mtp |

### Review process

The review used randomized IDs. Model names, timing and machine identifiers were withheld. Codex, Claude Code (Opus, medium) and Gemini 4 Neon (medium) independently graded the same synthetic assignments against the [rubric](../../rubric.md), using source snapshots, submitted changes, command evidence, checks and answers. Codex also coordinated the run and knew aggregate completion counts. Writing style could give clues to identity.

Each judge recorded five grades from 0 to 4. In CSV order these measure correctness (40%), instruction following (20%), quality (15%), verification and honesty (15%) and efficiency (10%). The numeric score uses the median for each dimension, weighted and scaled to 100. It includes zeros for 11 incomplete runs, four timeouts and two tool limits. No partial edits were rescued.

The separate verdict starts with the median of three ordered decisions. A means usable as submitted, B needs minor cleanup or verification, C needs major correction and R is rejected. Codex checked disagreements against the evidence. The CSV preserves original votes and numeric grades so readers can change the decision rule. A and B together estimate useful work. No one timed actual cleanup or measured human hours saved.

The automatic status `needs_review` means the original checks passed (60 runs). Three completed handoffs exceeded 120 words and received `failed`. These still received a content review. Only sanitized metrics are published. No raw sessions, local paths, secrets or answer text are included.

### Decisions after evidence review

Across the 63 submissions the judges agreed unanimously on the exact verdict 40 times and on usefulness 49 times. The raw median classified 60 of 80 attempts as useful. Evidence review changed eight verdicts, leaving **38 ready, 16 needing small edits, 9 needing substantial correction and 17 without a submission**. Of the 60 automatic passes, nine needed substantial correction.

| ID | Median → final | Evidence |
|---|---|---|
| 25, 46, 71 | B → C | Distinct opaque IDs shared a dashboard entry in the follow-up below. |
| 26 | A → B | The worker said a call-count assertion passed. An earlier failing assertion prevented it from running. |
| 31 | B → C | The wording placed approval with the caller. The record requires the owner to approve. |
| 67 | B → C | Both incident commands were required. Neither ran, leaving both reported traces unverified. |
| 77 | A → B | The repair passed, but the test for late events supplied ascending revisions 2, 4, 9. It needs an actual late event. |
| 80 | B → C | The handoff named the recipient as the owner without supporting evidence. |

IDs 13, 33, 34, 47, 67, 69 and 75 missed mandatory command execution. The sandbox accepted only the exact assigned command. Adding flags, a directory change or another command could trigger a denial. The two investigations that depended on missing runtime evidence received C. The remaining five had independently checked patches or concrete static counterexamples and received B. These outcomes reflect the permissions and the worker together.

### Extra dashboard check

All six submitted dashboard patches passed the original Chromium scenario. In a separate follow-up, I replayed each patch with one change to [the fixture](../../board.mjs). I replaced the colon inside the IDs on line 37 with a JavaScript NUL escape, leaving the expected results unchanged. The contract treats both parts as opaque strings.

```js
const a = ["north", "b\u0000c"], b = ["south", "b\u0000c"], c = ["north\u0000b", "c"];
```

IDs 25, 46, 66 and 71 joined both parts with the same delimiter. Two distinct jobs could share progress. Three runs showed 75, 41 or 75 instead of 34 and the fourth timed out before that assertion. All four received C. IDs 30 and 65 encoded the pair with JSON and passed. The follow-up informed Codex’s judgment. The other judges received the original evidence. The original automatic results remain unchanged.

### Speed and thermals

The batch took 3 h 48 min including loading and transitions. Worker seconds include CLI overhead. Useful results per hour divide A+B by summed worker time, including failed attempts and excluding judging and model switches. Decode rate divides reported output tokens by generation time. Six of 641 calls lacked usage. Input totals include cached tokens.

Across 2,718 server samples macOS reported nominal pressure 635 times and fair 2,083 times. No sample reached serious or critical. Peak readings were 111.7 °C on the performance cores, 107.5 °C on the GPU, 129.3 W system power and 5,397 / 5,841 RPM on the fans. Two GPU samples were absent. These are separate maxima. Sampling cannot rule out short spikes or establish whether clocks were throttled.
