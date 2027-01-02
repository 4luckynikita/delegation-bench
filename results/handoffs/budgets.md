# Output limits on Nano

When does an additional generation allowance lead to a correct result that the shorter generation could not deliver?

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
