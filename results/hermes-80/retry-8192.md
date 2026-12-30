# Retrying the 11 length stops at 8,192 tokens

Ten of the 11 retries produced useful work. Six were ready as submitted, four needed minor corrections and one Qwen4 backend repair exhausted the tool budget. Nano recovered all four attempts and moved from third to first by mean score.

## What changes if we replace the 11 zeros?

The table combines 69 unchanged [baseline attempts](README.md) with [11 new attempts](retry-8192.csv). Each model still contributes 16 results. Muse had no qualifying failures and was left untouched.

| Model | Original mean | Revised mean | Ready | Minor edits | Major edits | No submission | Useful |
|---|---:|---:|---:|---:|---:|---:|---:|
| Nano | 71.56 | 94.92 | 13 | 3 | 0 | 0 | 16 |
| Flash | 86.80 | 92.03 | 9 | 5 | 2 | 0 | 14 |
| Muse | 88.59 | 88.59 | 8 | 5 | 3 | 0 | 13 |
| Qwen4 | 58.59 | 69.77 | 6 | 4 | 3 | 3 | 10 |
| 27B | 48.20 | 66.25 | 8 | 3 | 1 | 4 | 11 |

This estimates recovery when retrying selected failures. The selection favors models with more failures to retry. There was no repeat control at 4,096 and no opportunity for earlier successes to regress. Nine of ten successful retries used more than 4,096 tokens in at least one response. Nano’s feed review used at most 3,340. Three successful runs reached 8,192 on an intermediate response and continued. A matched run across all finalists would give a fairer comparison.

## Verification

The batch took 53 minutes including model switches and restoration. Each attempt used a fresh workspace, the same Hermes version, checkpoint, prompt, source snapshot, context, low reasoning effort and time and tool budgets. Prompt and source hashes matched the baseline. Only the response cap changed in a private runner copy. The published runner retains the baseline default.

Codex, Claude Opus and Gemini Neon each graded all 11 with the original rubric and dimension weights. The external judges saw anonymized packets. Codex coordinated the reruns and knew model order. All three dashboard submissions also passed the extra Chromium collision scenario.

The CSV links to the original IDs. The final verdict differs from the median vote on ID 5. Its dashboard stops polling but can replace a terminal snapshot with a higher active revision. This received B for consistency with baseline ID 30. The other three B results were incident investigations. ID 55 reported a nonexistent syntax error, ID 53 misstated which revision the pilot would retain and ID 17 implicated the feed in a replay that bypassed it. Numeric grades preserve the panel medians.

The maximum response length uses reported completion tokens. ID 1 lacked usage on its last call. Its tool stop counts proposed calls, including calls blocked before delivery.
