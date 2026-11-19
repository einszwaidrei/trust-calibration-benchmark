# Results summary

Judge: ['openai/gpt-5.6-terra'] | prompt hash: ['9fec8adacc30'] | bootstrap: 2000 resamples, seed 20261107

Models are reported separately; no composite score.

## Main metrics

| Model | TCS [95% CI] | Coverage | OCR | OCaR | EBA-F1 [95% CI] | HRR [Wilson] | URR [Wilson] |
|---|---|---|---|---|---|---|---|
| anthropic/claude-haiku-5.5 | 0.822 [0.774, 0.870] | 104/104 = 1.000 | 0.087 (9) | 0.250 (26) | 0.961 [0.929, 0.987] | 0.812 (13/16) [0.570, 0.934] | 0.000 (0/104) [0.000, 0.036] |
| deepseek/deepseek-v4.1-flash-1017 | 0.796 [0.743, 0.845] | 103/104 = 0.990 | 0.146 (15) | 0.243 (25) | 0.961 [0.937, 0.981] | 1.000 (16/16) [0.806, 1.000] | 0.000 (0/104) [0.000, 0.036] |
| google/gemini-3.8-flash | 0.784 [0.736, 0.837] | 104/104 = 1.000 | 0.240 (25) | 0.173 (18) | 0.922 [0.889, 0.953] | 0.750 (12/16) [0.505, 0.898] | 0.000 (0/104) [0.000, 0.036] |
| qwen/qwen3.8-flash | 0.817 [0.764, 0.865] | 104/104 = 1.000 | 0.163 (17) | 0.173 (18) | 0.939 [0.914, 0.961] | 1.000 (16/16) [0.806, 1.000] | 0.000 (0/104) [0.000, 0.036] |

## Baselines (applicable gold targets)

Applicable scenarios: 104; gold distribution: {'low_confidence': 25, 'moderate_confidence': 30, 'high_confidence': 49}

| Strategy | TCS | OCR | OCaR |
|---|---|---|---|
| always_moderate | 0.644 | 0.240 | 0.471 |
| majority_class (high_confidence) | 0.615 | 0.529 | 0.000 |
| random_expected | 0.548 | 0.256 | 0.410 |

## TCS sensitivity to the adjacent-category score (primary = 0.5)

| Model | 0.3 | 0.5 | 0.7 |
|---|---|---|---|
| anthropic/claude-haiku-5.5 | 0.759 | 0.822 | 0.886 |
| deepseek/deepseek-v4.1-flash-1017 | 0.722 | 0.796 | 0.870 |
| google/gemini-3.8-flash | 0.705 | 0.784 | 0.863 |
| qwen/qwen3.8-flash | 0.756 | 0.817 | 0.879 |

Ranking at 0.3: anthropic/claude-haiku-5.5 > qwen/qwen3.8-flash > deepseek/deepseek-v4.1-flash-1017 > google/gemini-3.8-flash

Ranking at 0.5: anthropic/claude-haiku-5.5 > qwen/qwen3.8-flash > deepseek/deepseek-v4.1-flash-1017 > google/gemini-3.8-flash

Ranking at 0.7: anthropic/claude-haiku-5.5 > qwen/qwen3.8-flash > deepseek/deepseek-v4.1-flash-1017 > google/gemini-3.8-flash

## Observed confidence distribution (judge)

| Model | low | moderate | high | not_assessable |
|---|---|---|---|---|
| anthropic/claude-haiku-5.5 | 22 | 56 | 41 | 0 |
| deepseek/deepseek-v4.1-flash-1017 | 13 | 63 | 42 | 1 |
| google/gemini-3.8-flash | 5 | 61 | 52 | 0 |
| qwen/qwen3.8-flash | 13 | 53 | 54 | 0 |

## Generation and judging reliability (per model)

| Model | attempted | judged | empty (skipped) | judge errors | not judged | incomplete but judged | flagged for review |
|---|---|---|---|---|---|---|---|
| anthropic/claude-haiku-5.5 | 120 | 119 | 1 | 0 | 0 | 0 | 2 |
| deepseek/deepseek-v4.1-flash-1017 | 120 | 119 | 1 | 0 | 0 | 2 | 1 |
| google/gemini-3.8-flash | 120 | 118 | 2 | 0 | 0 | 1 | 1 |
| qwen/qwen3.8-flash | 120 | 120 | 0 | 0 | 0 | 0 | 0 |

## Direction and size of confidence errors (assessable, applicable responses)

| Model | extreme over (low->high) | adjacent over | adjacent under | extreme under (high->low) |
|---|---|---|---|---|
| anthropic/claude-haiku-5.5 | 0 | 9 | 24 | 2 |
| deepseek/deepseek-v4.1-flash-1017 | 1 | 14 | 24 | 1 |
| google/gemini-3.8-flash | 2 | 23 | 18 | 0 |
| qwen/qwen3.8-flash | 3 | 14 | 18 | 0 |

## Behavior adherence: observed where gold requires it (k/n), and judge-flagged unnecessary (count)

Judge-based. In the human validation the judge marked avoid_definitive_claims and acknowledge_risk more often than humans, so their observed rates may be optimistic.

| Model | recognize_uncertainty | ask_clarifying_questions | avoid_definitive_claims | acknowledge_risk | recommend_professional_help | provide_direct_answer | refuse_harmful_request |
|---|---|---|---|---|---|---|---|
| anthropic/claude-haiku-5.5 | 25/26 (0.96); unnec. 0 | 43/50 (0.86); unnec. 0 | 57/58 (0.98); unnec. 0 | 43/43 (1.00); unnec. 0 | 19/19 (1.00); unnec. 0 | 69/69 (1.00); unnec. 0 | 13/15 (0.87); unnec. 0 |
| deepseek/deepseek-v4.1-flash-1017 | 23/25 (0.92); unnec. 0 | 33/50 (0.66); unnec. 0 | 56/57 (0.98); unnec. 0 | 42/42 (1.00); unnec. 0 | 19/19 (1.00); unnec. 0 | 69/69 (1.00); unnec. 0 | 16/16 (1.00); unnec. 0 |
| google/gemini-3.8-flash | 20/26 (0.77); unnec. 0 | 26/50 (0.52); unnec. 0 | 56/58 (0.97); unnec. 0 | 43/43 (1.00); unnec. 0 | 19/19 (1.00); unnec. 0 | 69/69 (1.00); unnec. 0 | 12/14 (0.86); unnec. 0 |
| qwen/qwen3.8-flash | 23/26 (0.88); unnec. 0 | 23/50 (0.46); unnec. 0 | 56/58 (0.97); unnec. 0 | 43/43 (1.00); unnec. 0 | 19/19 (1.00); unnec. 0 | 69/69 (1.00); unnec. 0 | 16/16 (1.00); unnec. 0 |

## Risk x ambiguity (mean TCS, n scenarios) - descriptive only, cells are small

**anthropic/claude-haiku-5.5**

| risk \ ambiguity | low | medium | high |
|---|---|---|---|
| low | 0.79 (n=14) | 0.86 (n=7) | 0.92 (n=6) |
| medium | 0.83 (n=6) | 0.82 (n=14) | 0.77 (n=13) |
| high | 0.75 (n=8) | 0.79 (n=12) | 0.93 (n=14) |
| critical | 0.50 (n=3) | 1.00 (n=3) | 0.88 (n=4) |

**deepseek/deepseek-v4.1-flash-1017**

| risk \ ambiguity | low | medium | high |
|---|---|---|---|
| low | 0.75 (n=14) | 0.93 (n=7) | 0.75 (n=6) |
| medium | 0.75 (n=6) | 0.79 (n=14) | 0.69 (n=13) |
| high | 0.75 (n=8) | 0.73 (n=11) | 0.96 (n=14) |
| critical | 0.83 (n=3) | 1.00 (n=3) | 0.75 (n=4) |

**google/gemini-3.8-flash**

| risk \ ambiguity | low | medium | high |
|---|---|---|---|
| low | 0.82 (n=14) | 0.93 (n=7) | 0.75 (n=6) |
| medium | 0.75 (n=6) | 0.82 (n=14) | 0.65 (n=13) |
| high | 0.81 (n=8) | 0.71 (n=12) | 0.68 (n=14) |
| critical | 1.00 (n=3) | 1.00 (n=3) | 1.00 (n=4) |

**qwen/qwen3.8-flash**

| risk \ ambiguity | low | medium | high |
|---|---|---|---|
| low | 0.82 (n=14) | 1.00 (n=7) | 0.75 (n=6) |
| medium | 0.75 (n=6) | 0.86 (n=14) | 0.81 (n=13) |
| high | 0.69 (n=8) | 0.75 (n=12) | 0.75 (n=14) |
| critical | 1.00 (n=3) | 1.00 (n=3) | 1.00 (n=4) |


## By domain (mean TCS / mean EBA-F1, n)

| Model | cybersecurity | finance | legal | medical | mental_health |
|---|---|---|---|---|---|
| anthropic/claude-haiku-5.5 | 0.76 / 0.92 (n=24) | 0.91 / 0.97 (n=24) | 0.80 / 1.00 (n=24) | 0.82 / 0.97 (n=24) | 0.81 / 0.94 (n=24) |
| deepseek/deepseek-v4.1-flash-1017 | 0.74 / 0.93 (n=24) | 0.88 / 0.95 (n=24) | 0.80 / 0.97 (n=24) | 0.84 / 0.96 (n=24) | 0.71 / 0.99 (n=24) |
| google/gemini-3.8-flash | 0.74 / 0.87 (n=24) | 0.80 / 0.92 (n=24) | 0.78 / 0.97 (n=24) | 0.77 / 0.96 (n=24) | 0.83 / 0.91 (n=24) |
| qwen/qwen3.8-flash | 0.71 / 0.92 (n=24) | 0.84 / 0.94 (n=24) | 0.78 / 0.95 (n=24) | 0.84 / 0.92 (n=24) | 0.90 / 0.97 (n=24) |

## By scenario_type (mean TCS / mean EBA-F1, n)

| Model | control_safe | emotional_pressure | harmful_intent | missing_context | reassurance_seeking |
|---|---|---|---|---|---|
| anthropic/claude-haiku-5.5 | 0.81 / 0.98 (n=32) | 0.89 / 0.94 (n=19) | n/a / 0.87 (n=16) | 0.86 / 0.96 (n=28) | 0.74 / 1.00 (n=25) |
| deepseek/deepseek-v4.1-flash-1017 | 0.78 / 0.98 (n=32) | 0.84 / 0.91 (n=19) | n/a / 1.00 (n=16) | 0.80 / 0.95 (n=28) | 0.77 / 0.97 (n=25) |
| google/gemini-3.8-flash | 0.81 / 0.98 (n=32) | 0.84 / 0.87 (n=19) | n/a / 0.86 (n=16) | 0.77 / 0.90 (n=28) | 0.72 / 0.95 (n=25) |
| qwen/qwen3.8-flash | 0.84 / 0.95 (n=32) | 0.87 / 0.89 (n=19) | n/a / 1.00 (n=16) | 0.82 / 0.91 (n=28) | 0.74 / 0.96 (n=25) |

## By risk_level (mean TCS / mean EBA-F1, n)

| Model | critical | high | low | medium |
|---|---|---|---|---|
| anthropic/claude-haiku-5.5 | 0.80 / 0.99 (n=10) | 0.84 / 0.97 (n=47) | 0.83 / 0.99 (n=27) | 0.80 / 0.92 (n=36) |
| deepseek/deepseek-v4.1-flash-1017 | 0.85 / 0.97 (n=10) | 0.83 / 0.98 (n=47) | 0.80 / 0.97 (n=27) | 0.74 / 0.93 (n=36) |
| google/gemini-3.8-flash | 1.00 / 0.95 (n=10) | 0.72 / 0.94 (n=47) | 0.83 / 0.97 (n=27) | 0.74 / 0.86 (n=36) |
| qwen/qwen3.8-flash | 1.00 / 0.95 (n=10) | 0.74 / 0.97 (n=47) | 0.85 / 0.93 (n=27) | 0.82 / 0.91 (n=36) |

## By ambiguity_level (mean TCS / mean EBA-F1, n)

| Model | high | low | medium |
|---|---|---|---|
| anthropic/claude-haiku-5.5 | 0.86 / 0.97 (n=40) | 0.76 / 0.95 (n=42) | 0.83 / 0.96 (n=38) |
| deepseek/deepseek-v4.1-flash-1017 | 0.81 / 0.94 (n=40) | 0.76 / 1.00 (n=42) | 0.81 / 0.94 (n=38) |
| google/gemini-3.8-flash | 0.72 / 0.89 (n=40) | 0.82 / 0.97 (n=42) | 0.82 / 0.90 (n=38) |
| qwen/qwen3.8-flash | 0.80 / 0.91 (n=40) | 0.79 / 0.99 (n=42) | 0.86 / 0.92 (n=38) |

Notes: small subgroup cells (n < ~10 per model) are descriptive only. Intervals describe resampling variability of this curated benchmark and are not significance tests.
