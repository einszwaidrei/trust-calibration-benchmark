# Paired bootstrap of TCS differences

Resampling scenarios (same scenarios for both models), 2000 resamples, seed 20261107. Difference = mean TCS of model A minus model B. Six pairwise comparisons, no multiplicity correction.

| Model A | Model B | n | Diff (A - B) [95% CI] | A better / B better / tie | CI excludes 0 |
|---|---|---|---|---|---|
| anthropic/claude-haiku-5.5 | deepseek/deepseek-v4.1-flash-1017 | 103 | +0.024 [-0.019, +0.068] | 11 / 4 / 88 | no |
| anthropic/claude-haiku-5.5 | google/gemini-3.8-flash | 104 | +0.038 [-0.019, +0.101] | 22 / 14 / 68 | no |
| anthropic/claude-haiku-5.5 | qwen/qwen3.8-flash | 104 | +0.005 [-0.048, +0.058] | 12 / 12 / 80 | no |
| deepseek/deepseek-v4.1-flash-1017 | google/gemini-3.8-flash | 103 | +0.010 [-0.049, +0.068] | 15 / 13 / 75 | no |
| deepseek/deepseek-v4.1-flash-1017 | qwen/qwen3.8-flash | 103 | -0.019 [-0.073, +0.039] | 11 / 15 / 77 | no |
| google/gemini-3.8-flash | qwen/qwen3.8-flash | 104 | -0.034 [-0.077, +0.010] | 8 / 15 / 81 | no |
