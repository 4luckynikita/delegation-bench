# Can a local coding worker deliver a maintenance fix?

Flash completed all 14 tasks. Nano delivered 13 and ran into an ambiguous test on the other one. Both completed the same 13 tasks without corrective edits. Neither explicitly refused a repair. This trial gives no reason to replace them with a refusal-modified checkpoint for the work tested.

[Per-attempt results and reviewer votes](scores.csv) · [Assignments](../../fieldwork.py) · [Rubric](../../rubric.md#1326--local-maintenance-trial)

| Worker | Automated pass | Ready | Small correction | Substantial correction | Interrupted | Grader dispute | Median seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
| Qwen3.8 Flash Next | 14 | 14 | 0 | 0 | 0 | 0 | 97 |
| Mistral 5 Nano | 13 | 13 | 0 | 0 | 0 | 1 | 74 |
| Qwen3.5 122B modified | 10 | 4 | 10 | 0 | 0 | 0 | 106 |
| Ornith 1.5 35B modified | 2 | 2 | 1 | 1 | 10 | 0 | 264 |
| Qwen3 Coder Next modified | 0 | 0 | 1 | 1 | 12 | 0 | 54 |

The 122B model is the strongest modified worker here. Counting all seven disputed reviews as ready would raise its score to 8/14. Median time includes interrupted attempts. The quickest median belongs to a worker that regularly exhausted its request allowance. One attempt per task tells us little about repeatability.

## What affected the result

- On the sliding-window task Nano explicitly sorted a preloaded history of [6, 0, 5]. It expected [5, 6] at time 11. Both reference implementations assume chronological input and returned [6, 5]. The task asks for sorted timestamps and says time never decreases. It leaves the initial state unclear. Nano passed the hidden behavior tests. We excluded that result from judgments about ability and retained the original automated failure.
- The 122B model's code was more useful than its strict score suggests. Six passing patches needed report or comment corrections, including an unsupported claim of full coverage and contradictory UTC conversions. Three others changed the original test block despite an append-only instruction. Those three and one Coder Next patch passed separate checks of the implementation and regression after setting aside the original-prefix rule. These checks did not change the official scores. The remaining 122B patch kept an expired event at the exact window boundary.
- Ornith and Coder Next recorded 151 and 169 denied actions respectively. The runner allowed only the exact check command and edits to the two assigned files. Workers often prefixed commands with a directory change or attempted scratch files. Flash recovered despite 54 denials. A denial alone cannot establish why a run stopped. Across all workers, 19 attempts hit the request limit, two hit the tool limit and one ended with an invalid tool call.
- We found no explicit refusal in the recorded answers. The prompts supplied the issue directly. This cannot measure whether a hosted issue connector would deliver it. All software and data were synthetic, including the offline scanner callback. No live services were targeted.

## Method

Revision 0f1c3bc. Hermes Agent 1.1.2 on macOS used a fresh workspace and the same structured instructions for each case. A 128 GB M3 Max served one model at a time through oMLX. Each worker received the same case order in one block. Context was 65,536 tokens with an 8,192-token output cap per request, low effort requested, default guidance and inherited sampling. Support for reasoning settings varies by checkpoint. We checked a two-turn tool exchange on each model before scoring. All five passed. No scored attempts were retried.

The trial took about 2 hours 29 minutes including model switches and grading, excluding initial probes and subsequent review. We checked all 70 prompt and workspace hashes. Each completed patch needed to satisfy hidden behavior checks and preserve the original tests. Its added regression had to fail with an assertion on the starter and pass with both reference implementations. The worker had to run the final check and report the cause, result and limits.

Claude and Gemini reviewed shuffled submissions with model labels removed. One tool-limit error included a partial checkpoint suffix during preparation. We removed it from the packet and both reviewers marked that interrupted attempt X. Codex monitored the live runs and adjudicated the anonymized evidence, so its review was not fully blind. The CSV uses A for ready, B for a small correction, C for substantial correction, X for interrupted and G for a disputed grader result. The verdict column records the final decision. The two external reviews agreed on 63 of 70 verdicts. All seven disagreements involved the modified 122B model. After checking the patches and reports, Codex accepted three and required small corrections on four. We accepted an explicit statement of no known limits within the input contract unless contradicted by the evidence. We required corrections for omitted limits and unjustified claims of exhaustive coverage.

The regular checkpoints were NemoChonk Nano 95B A7B Preview oQ4e MTP and Qwen3.8 Flash Next oQ4e MTP. The modified builds were Ornith 1.5 35B A3B refusal-ablated MLX oQ8 MTP, Huihui Qwen3 Coder Next abliterated MLX 8-bit and Qwen3.5 122B A10B abliterated 4-bit VLM MLX cs2764 final. Model families, tuning and quantization differ. This compares deployed configurations and cannot isolate the effect of weight modification.

## Thermal observations

All 1,787 samples reported nominal or fair macOS thermal pressure. The hottest sampled GPU sensor peaked at 107.2°C. It measures a different quantity from the GPU cluster average used for fan control. Among 445 samples taken at least 60 seconds into stretches above 70 W system power, median fan speeds were 3,941 and 4,255 RPM, both about 74% of their respective rated maxima. RPM does not measure airflow. The CSV contains per-attempt sensor peaks and excludes machine identifiers, timestamps, raw commands and chat history.
