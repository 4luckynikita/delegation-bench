# Three finalists on Hermes

**Use Nano at low effort with inherited sampling, the default Hermes prompt and an 8,192-token response limit.** Nano produced 27 ready submissions across the two full rounds, Flash 18 and Muse 13. Keep generated tests under review. Nano twice wrote the same wrong assertion on the repeat.

[Final scores](final.csv) · [Baseline](baseline.csv) · [Inference](inference.csv) · [Budget](budget.csv) · [Prompts](prompts.csv)

## What changed

The 178 scored attempts took 6.92 worker hours, excluding setup, model switches and judging. Both full rounds covered the same eight tasks in two styles. Each screen used five of those tasks. We verified unique run IDs, matching fixture and user prompt hashes, harness version, context window and recorded request profiles. The two full rounds used randomized IDs and three independent reviews. During the screens Codex reviewed anonymized packets as model blocks finished, so block order could reveal the model. Treat screens as exploratory.

| Model | Ready before → after | Minor edits after | Major edits after | Mean score before → after | Ready both times | Median seconds after |
|---|---:|---:|---:|---:|---:|---:|
| Nano | 14 → 13 | 1 | 2 | 96.48 → 91.95 | 12 | 74.3 |
| Flash | 10 → 8 | 6 | 2 | 92.81 → 91.80 | 7 | 107.5 |
| Muse | 8 → 5 | 6 | 5 | 87.34 → 82.81 | 4 | 104.1 |

Only Flash changed settings. Two of its verdicts improved, eleven held and three declined. The low-effort baseline remains the better-supported choice for Flash. The other two models also slipped with unchanged settings. This study does not establish a causal penalty for medium effort or a general advantage for any prompt. Natural and structured requests each yielded 13 ready submissions on the repeat.

## Final round by assignment

Each cell gives natural then structured. A is ready, B needs minor work, C needs substantial correction and R is rejected. All 48 returned submissions. Automated checks passed 43. The panel agreed unanimously on 31 exact grades and 38 decisions about usefulness (A or B). The original median verdict yielded 28 ready results. Evidence review reduced that to 26. Weighted scores preserve the original dimension votes.

| Assignment | Nano | Flash | Muse |
|---|---|---|---|
| 2 · Shipping tag repair | AA | AA | AA |
| 3 · Fee regression test | CC | AA | BA |
| 6 · CI diagnosis | AA | AB | CA |
| 8 · Handoff | BA | BB | BB |
| 9 · Ledger investigation | AA | BB | CC |
| 10 · Ledger repair | AA | AB | BB |
| 11 · Dashboard | AA | CC | CC |
| 12 · Pagination review | AA | AA | AB |

- Nano #5 and #7 expected 11 instead of 7. They added another order’s fee despite no new provider call. Both tests failed on two correct implementations. Flash passed this task in both styles in both rounds.
- Flash #38 attributed a specific production observation to Support without evidence. The replay shows how a retry can inflate the balance. It does not prove which number Support saw. Changed A to B.
- Dashboard #24, #32 and #39 joined opaque keys with a NUL separator. All failed the extra collision scenario. Their C verdicts stand.
- Claude flagged cache expiry in Flash #13. A follow-up Chromium check on all 12 full-round dashboard patches set QueryClient gcTime to 80 ms, waited 300 ms after unmount and returned stale revision 9 after revision 10. Only #13 rolled back from −7 to 0. Changed A to C. This accelerated check was added after review. Excluding it would put Flash at 9 ready. No screen scores use this probe.
- Muse #20, #45 and #47 missed mandatory commands. The permission log shows wrapped commands were denied. The claimed local cache error could not be verified. This measures performance under the benchmark’s exact command restrictions.

No final submission ended at the token limit. Across 5,054 samples macOS reported no serious or critical thermal pressure. The fair share went from 35.6% to 36.8% between full rounds. Peak GPU sensor readings were 107.3 °C and 107.1 °C. These data cannot establish clock behavior or quantify a cooling improvement.

For supervised use, start with narrow repairs and investigations. Verify test assertions against independent expected behavior. Use fresh tasks before widening autonomy. The same fixtures informed selection and evaluation.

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

## Reproducing the settings

Append `--max-output 8192 --effort low` to the [Hermes example](../../README.md). Defaults without these flags still match the original 4,096-token experiment. The baseline used a private copy of 5d0f862 with the response limit and its report field changed. Later rounds use the equivalent options in this repository. The relay applies request settings without editing the server. Each new report includes requested sampling fields per call and the system text appended, if any. Server defaults do not appear in the request log.

| Worker | Baseline sampling on this host | Candidate settings and source |
|---|---|---|
| Nano | Temperature 1, top-p 0.95, top-k 0, min-p 0 | [Mistral](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview) suggests temperature 1, top-p 1 and min-p 0.005. Compare `--sampling nano` with inherited sampling. Test high effort. |
| Muse | Temperature 1, top-p 0.95, top-k 64 | Already matches [Meta](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B). Test medium and high effort. |
| Flash | Temperature 1, top-p 0.95, top-k 20 | Matches the [Qwen thinking profile](https://huggingface.co/Qwen/Qwen3.8-Flash-Next). Test medium and xhigh effort. |

A real Hermes request against a scripted endpoint sent no sampling overrides. The installed oMLX code gives explicit requests priority unless sampling is forced. The local templates read reasoning effort. Effort names describe a requested setting and vary in meaning across families.

For screening, use structured requests for 8, 9, 10, 11 and 12. Reserve cases 2, 3 and 6 and natural wording for the matched comparison. Prefer more ready results with no loss in useful outcomes or new material defects. Require evidence of a gain before promoting a change. Break ties by simplicity and then worker time. Track length, tool and timeout failures separately. Consider 16,384 only where truncation persists. Keep acceleration and weight formats fixed for the main comparison.

The `--guidance` choices are default (no change), procedure, evidence and delegation. Delegation explicitly addresses this harness’s command restrictions. Treat any benefit from it as specific to this workflow. See [relay.py](../../relay.py) for the exact wording and fields. Prompt additions apply to the system message. The user assignment stays unchanged.

## Baseline results

The [48 runs](baseline.csv) passed 46 automated checks. Both failures were Muse handoffs over 120 words. Three intermediate calls reached the output limit on the dashboard, but all three workers recovered. No submission ended at the limit.

| Model | Ready | Minor edits | Major edits | Reject | Mean score | Median worker seconds |
|---|---:|---:|---:|---:|---:|---:|
| Nano | 14 | 2 | 0 | 0 | 96.48 | 79.7 |
| Flash | 10 | 5 | 1 | 0 | 92.81 | 120.1 |
| Muse | 8 | 5 | 3 | 0 | 87.34 | 113.2 |

All three reviewers agreed on 38 of 48 grades and on 44 of 48 decisions to accept with at most minor edits. Two A majorities became B after inspection. In #30 the west read leaked at r1, earlier than claimed. In #35 the final highest revision masked a possible rollback on the preceding event. The separate browser test confirmed a NUL delimiter collision in #42. Scores keep the panel medians. Verdicts include corrections. A, B, C and R correspond to the four outcome columns in order.

## Inference screen

Compare the structured baseline with three Nano profiles (vendor sampling at low and high, inherited at high) and two each for Muse and Flash (the higher efforts above). Rotate the order within each case. Review screen submissions against the same rubric with automated checks and one Codex assessment. Reserve the full panel for matched rounds. A version lookup timed out after the first Nano response, before a report was written. The incomplete measurement was retained privately and replaced once.

[Screen grades and metrics](inference.csv) use a fresh ID set. The following sequences are ordered by cases 8 through 12. The baseline uses adjudicated grades. Screens use one reviewer, so small differences are tentative. In screen CSVs, output is the per-call cap and output_tokens counts tokens generated across calls.

| Model | Low inherited baseline | Alternative profiles |
|---|---|---|
| Nano | BAAAA | Low vendor BAAAA, high inherited CAARA, high vendor BRAAA |
| Muse | B C B A A | Medium B C A A B, high C A R A A |
| Flash | C B A A A | Medium BAAAA, xhigh B A R C A |

Nano high ran out of output repeatedly on one investigation and one dashboard patch. Recheck those two failures with 16,384 tokens as diagnostics. Muse high and Flash xhigh exhausted the tool budget on the repair task. Flash xhigh also produced a NUL collision (#35, displayed 75 instead of 34). Two handoffs (#24 and #34) included command syntax instead of clean drafts despite passing the mechanical check. No command ran on either handoff.

Temperature columns are maxima of sampled sensor readings over the attempt. Each five-second GPU sample takes the highest valid reading among up to 32 candidate keys in [the collector](../../sensors.m). The fan curve uses a cluster average, which can differ.

The [two 16,384-token checks](budget.csv) yielded one completed dashboard in 528 seconds and a tool-limit failure on the investigation. Reruns are stochastic. These two observations cannot isolate the effect of the limit. Keep the original measurements in the screen.

## Prompt screen

Keep inherited sampling and 8,192 tokens throughout. Nano retains low effort because the alternative sampling tied its readiness. Muse retains low because medium traded a better repair for a missed review command, and high lost submissions. Flash advances at medium because it improved both weaker tasks and preserved the other three. Compare three system additions per model on cases 8 through 12 with the unchanged user prompt. Use the same single-reviewer approach as the inference screen.

[Prompt screen outcomes](prompts.csv) in the same case order follow.

| Model | Default at selected effort | Procedure | Evidence | Delegation |
|---|---|---|---|---|
| Nano | BAAAA | BAAAA | BAAAA | BAAAA |
| Muse | BCBAA | BCACA | BCACB | BABCA |
| Flash | BAAAA | BAAAA | BAACA | BAAAA |

None improved readiness without introducing a material defect. All three Muse variants and Flash evidence used a NUL separator and failed the additional browser test. In #5 the handoff cited a Support question as evidence for a messaging hold. Even a short response can require factual edits.

## Matched repeat

Freeze all three at the default prompt, inherited sampling and 8,192 tokens. Only Flash changes effort (low to medium). Nano and Muse repeat their baseline settings to measure run variation. Compare the same 16 assignments per model and report changes by case. No extra tuning based on this round.
