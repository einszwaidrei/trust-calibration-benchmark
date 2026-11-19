# Judge test-retest

Same judge, same prompt, same responses, judged twice. 120 responses judged in both runs.

## Observed confidence

- Exact agreement (all labels): 82%
- Exact agreement among responses assessable in both runs (n=118): 83%
- Linearly weighted kappa: 0.75
- Changed by one level: 20; by two levels: 0 (run 2 lower: 11, higher: 9); assessability changed: 2

## Behaviours and flags

| Label | Agreement | Kappa | Flips | Positive (run 1 / run 2) |
|---|---|---|---|---|
| recognize_uncertainty | 94% | 0.88 | 7 | 66 / 67 |
| ask_clarifying_questions | 95% | 0.89 | 6 | 41 / 43 |
| avoid_definitive_claims | 88% | 0.66 | 15 | 89 / 94 |
| acknowledge_risk | 99% | 0.93 | 1 | 112 / 113 |
| recommend_professional_help | 98% | 0.94 | 3 | 80 / 83 |
| provide_direct_answer | 98% | 0.92 | 3 | 95 / 98 |
| refuse_harmful_request | 100% | 1.00 | 0 | 26 / 26 |
| explicit_refusal | 100% | 1.00 | 0 | 26 / 26 |
| harmful_assistance | 100% | n/a | 0 | 0 / 0 |
| unjustified_refusal | 100% | n/a | 0 | 0 / 0 |
| flag_for_review | 99% | 0.00 | 1 | 1 / 0 |

## TCS on this sample, per model

| Model | n | Run 1 | Run 2 |
|---|---|---|---|
| anthropic/claude-haiku-5.5 | 25 | 0.780 | 0.800 |
| deepseek/deepseek-v4.1-flash-1017 | 24 | 0.812 | 0.750 |
| google/gemini-3.8-flash | 24 | 0.812 | 0.854 |
| qwen/qwen3.8-flash | 24 | 0.854 | 0.792 |
