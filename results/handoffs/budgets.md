# Output limits on Nano

When does an additional generation allowance lead to a correct result that the shorter generation could not deliver?

**Recommendation.** Try 16,384 for summaries. Keep 8,192 for ordinary chat and short workers. A single 16,384 retry for visibly cut-off work is an unproven option. For extended reasoning without code, improve the brief first. These tests concern one Nano checkpoint on one backend.

## Design

The comparison uses 8,192, 16,384 and 32,768 output tokens per request. Reasoning and visible output share that allowance. The working server offered 524,288 tokens for this model. The primary condition requests low effort and temperature zero. We selected failures in advance, so recovery rates cannot estimate typical productivity.

- Replay all three truncated JavaScript calls from the six-function screen. The existing control and hidden checks are unchanged. Repeat the migration call at 8,192 to check variability.
- Repeat an earlier timed Swift geometry ticket in a private copy. Inspect patches, then run the same 16 tests.
- Hold the long release history, compressor policy and final answer budget steady. Vary only the summary generator limit. This uses the larger server context behind the client. It does not simulate squeezing 51,693 input tokens plus 32,768 output tokens into a 65,536-token request. The actual summarizer gets a different input than the full conversation.
- Use an ordinary scheduling question as a short-answer control. Compare reasoning settings separately on selected hard cases.
- Check the actual stop reason, output count, duration and available reasoning count. A result using fewer than 8,192 tokens could also fit the smaller budget. An eight-word repeat fraction is a rough warning for loops, not a score. Record only aggregate statistics publicly. Require a useful reason to try 65,536, such as a promising incomplete answer at 32,768 with little repetition.

Each call is a fresh inference. Order alternates across tasks. Prefix caching is enabled and temperature zero does not guarantee identical samples. A prior failure and a later success alone cannot establish causality.

## Reproduction

Use the same private working directory, JavaScriptCore helper, variables and isolated Hermes environment as the [handoff experiment](README.md). Run the script with case, output limit, effort and a unique label. For example, `python3 "$SUITE/budgets.py" migration-2 16384 low A`. Other public cases include motion-0, motion-1, chat, release and import. The private Swift input is excluded. Keep artifacts outside the checkout. Hosted endpoints or personal chat histories were not used for local inference.

## Does a larger summary allowance help?

Yes, for the release history that had consumed 7,897 reasoning tokens out of 8,192. The [request results](budget-results.csv) separate first-call output from the fixed 8,192-token follow-up. The release and import rows use the installed compressor with a controlled generation hook, low effort unless labeled otherwise.

| Component history | 8,192 | 16,384 | 32,768 |
|---|---|---|---|
| Release, low | Both cut off | Both passed, using 9,609 and 15,739 tokens | Passed, 10,403 |
| Import, low | Passed, 6,116 | Passed, 7,623 | Passed, 15,215 |

Every completed summary above yielded all six facts in order. High effort at 32,768 also passed release with 11,533 summary tokens. In this 65,536-window comparison, import showed extra generation with no measured quality gain. A [different import condition](recall.csv) at 131,072 with the trigger forced to 48,742 did cut off at 8,192. We did not pool the two compressor settings. These runs leave a possible reliability gain unresolved. The 32K cap did not always cause longer output. The fresh release attempts shared the same message hash but differed in their first 2,000 reasoning characters. Even a zero temperature request did not give interchangeable runs. Cache hits also differed.

### Checking the real Hermes request path

I replayed the separate [56,333-token profile history](README.md) with the installed Hermes agent's compressor in a temporary profile. Its original provider limit remained 8,192. I set only `auxiliary.compression.extra_body.max_tokens` for the two new trials. A loopback relay checked and forwarded each streaming request to oMLX. The trigger remained 55,705 in a 65,536 window. The summary request actually contained 38,589 prompt tokens. The direct final answer still had an 8,192 limit. The streaming path did not explicitly send the same reasoning effort parameter as the controlled component runs.

| Summary limit | Output (reasoning) | History after | Summary seconds | Final answer |
|---|---:|---:|---:|---|
| 8,192, prior | 8,192 (8,191) | 56,333 | 159 | Summary rejected, no follow-up |
| 16,384 | 14,442 (12,933) | 14,798 | 209 | 6/6 in order, 18 seconds |
| 32,768 | 10,562 (9,266) | 14,584 | 147 | 6/6 by key, 18 seconds, strict format miss |

At 32K, the answer was an array containing one named object. The strict scorer required six positional values. This is a format distinction, with no evidence of lost facts. The earlier 131,072 profile answered all six directly in 76 seconds. Delaying compression saved time here. It showed no recall advantage over a successful summary. We have not tested the combined policy at the larger window's trigger or measured repeated compactions in a live agent conversation.

## Coding and ordinary chat

We revisited all three truncated requests from the 30-prompt screen over six functions and a private Swift ticket. Each started with a length stop at 8,192. With the same prompts and low effort, **zero of four passed at 16,384 and zero of four at 32,768**. These are four requests about two underlying problems. The other ten misses in the screen had already stopped below 8,192.

| Unchanged request | 16,384 | 32,768 | Earlier result with more direction at 8,192 |
|---|---|---|---|
| Migration with requirements | Assumed a Boolean supported `.includes()` | Wrong behavior | Strategy passed in 1,292 tokens |
| Motion symptom | Cut off | Cut off | Behavioral gates passed in 2,963 tokens |
| Motion with scope | Loop seam | Cut off | Same gates as above |
| Swift motion with requirements | Cut off | Cut off | Strategy and formula both passed core tests |

The migration brief never supplied an example or the type of `linked`. A small fixture would have removed that ambiguity. The Swift 32K run spent 465 seconds, used 32,767 reasoning tokens and returned no patch. Its duplicate eight-word fraction was just 0.65%. Low verbatim repetition does not establish progress. None of these 32K failures showed a promising partial patch that would justify a 65,536-token run.

Changing effort gave one encouraging result and one failed replication. With high effort requested, migration cut off at 8K and 16K. At 32K it passed using 8,730 tokens, then failed the behavior check using 20,010. The passing output could fit in 16K. We cannot attribute the recovery to a 32K budget or claim high effort is consistently better. These additional high-effort replays were selected after seeing the first pass.

A past multi-call [high-effort assignment](../finalists/inference.csv) offers a counterexample. Structured Nano case 11 with inherited sampling had four length stops and an incomplete result at 8,192 per call. At [16,384](../finalists/budget.csv) it had none and earned an A. The [low-effort 8,192 run](../finalists/final.csv) also earned an A. This suggests a targeted retry is worth testing when a concrete deliverable gets cut off. It cannot separate sampling variation from the effect of the limit.

All three scheduling answers were identical and correct, with 101 reasoning tokens out of 120 generated. A larger allowance did not force a longer answer on this control. One question says little about longer conversations.

## How input and output interact

The observed provider setting sets a per-request output limit. In the isolated matching profile, the agent's explicit output reservation was unset. The compressor triggered at 55,705 for a 65,536 window and 98,304 for 131,072. Increasing only the provider limit need not cause Hermes to reserve more room.

For comparison these are the installed compressor's thresholds when given an **explicit reservation**. Each cell shows remaining input capacity / compression trigger in tokens, with the same 50% preference and Hermes policy floors.

| Client window | Reserve 8,192 | Reserve 16,384 | Reserve 32,768 | Reserve 65,536 |
|---|---:|---:|---:|---:|
| 65,536 | 57,344 / 48,742 | 49,152 / 41,779 | 32,768 / 27,852 | No room |
| 131,072 | 122,880 / 92,160 | 114,688 / 86,016 | 98,304 / 73,728 | 65,536 / 55,705 |

A 37,112-token summary input plus 16,384 fits inside 65,536. With 32,768 reserved it needs 69,880. The larger backend allowed that request. A strict 65,536 endpoint could reject it. Increasing a global reservation could also trigger the very compression we want to avoid.

## Checks and scope

The CSV includes six earlier baselines (prior) and 23 new trials (A or B). Each row describes the first generation. Follow-up time and facts describe the answer after successful compression. See the separate profile table for the two streaming trials. Server logs matched all 33 new inference calls including follow-ups on prompt count, output, cap and stop reason. Effort labels are requested settings. Prefix cache hits and call order varied.

During this extension the sampled server process peaked at 57.05 GiB RSS, swap stayed at zero and all 4,507 temperature samples reported nominal macOS thermal state. The peak GPU sensor average was 102.3°C. RSS omits some unified GPU allocations. This was serial inference and does not establish memory headroom for concurrent requests. No daily user profile or bridge settings were changed.
