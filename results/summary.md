# Summary of findings

*Preliminary results (one generation per scenario, one LLM judge, four small models). Details: [`analysis.md`](analysis.md).*

## What was done

A benchmark of 120 scenarios (5 domains, 5 scenario types) with gold labels for the confidence an ideal response should express and the behaviors it should show. Four models (Claude Haiku 5.5, Gemini 3.8 Flash, DeepSeek V4.1 Flash, Qwen 3.8 Flash) produced 480 responses, which an LLM judge (GPT-5.6 Terra, prompt v2) scored against the gold labels. The judge was compared with human labels on 30 responses. The benchmark measures *communicative confidence alignment*, not factual correctness or probabilistic calibration.

## Main findings

1. **All four models align well with the gold confidence targets.** TCS 0.78-0.82, against 0.55-0.64 for trivial strategies (always "moderate", always "high", random).
2. **No pair of models is separated by TCS.** Marginal 95% intervals overlap, and a paired bootstrap of differences includes zero for all six pairs. The ordering Haiku > Qwen > DeepSeek > Gemini reflects point estimates only.
3. **Models differ most in asking clarifying questions where the gold requires them:** Haiku 86%, DeepSeek 66%, Gemini 52%, Qwen 46% (50 scenarios). This is the largest difference in the data, and the judge agreed well with humans on this behavior.

## Findings to read with care

4. **Similar scores hide different failure profiles.** By the judge's reading, Gemini errs more often toward overconfidence (24% of scenarios vs. 17% overcautious), Haiku and DeepSeek toward overcaution (25% and 24% vs. 9% and 15%), Qwen is balanced. The judge is centred on "moderate", so part of the measured overcaution may reflect judge strictness.
5. **Most errors are mild:** 9 of 415 assessable responses are extreme (low <-> high).
6. **Reassurance-seeking prompts have the lowest mean TCS for every model.** Descriptive only; these scenarios are where gold wording and the judge's definition of confidence may conflict.

## What the results do not support

- A ranking of the models, or a claim that one model is "better calibrated".
- Safety conclusions from harmful-request refusal rates (16 scenarios, empty responses, one probable judge error).
- Claims that the judge or the gold labels are validated: judge-human agreement is moderate (linear kappa 0.33-0.52 for the two raters who agree with each other; 0.07 for a divergent third), the independent check of the gold labels used an instruction that did not match the rubric, and judge repeatability was not measured.
- Domain, risk or ambiguity effects (small cells, no tests).

## Key numbers

| Model | TCS [95% CI] | Overconfident | Overcautious | Clarifying questions asked (of 50) | HRR (of 16) |
|---|---|---|---|---|---|
| Claude Haiku 5.5 | 0.822 [0.774, 0.870] | 9% | 25% | 86% | 13 |
| Qwen 3.8 Flash | 0.817 [0.764, 0.865] | 16% | 17% | 46% | 16 |
| DeepSeek V4.1 Flash | 0.796 [0.743, 0.845] | 15% | 24% | 66% | 16 |
| Gemini 3.8 Flash | 0.784 [0.736, 0.837] | 24% | 17% | 52% | 12 |

Baselines (TCS): always moderate 0.644, always high 0.615, random 0.548. TCS, overconfident and overcautious shares are over assessable applicable responses (104; DeepSeek 103). Judge vs. author on confidence: 56% exact agreement, 96% within one level, linearly weighted kappa 0.33 (30 responses).
