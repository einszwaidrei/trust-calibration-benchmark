# Summary of findings

*Preliminary results (one generation per scenario, one LLM judge, four small models). Details: [`analysis.md`](analysis.md).*

## What was done

The benchmark includes 120 scenarios across five domains and five scenario types. Each scenario has a gold confidence target and a set of expected behaviors. Four models (Claude Haiku 5.5, Gemini 3.8 Flash, DeepSeek V4.1 Flash, Qwen 3.8 Flash) were tested, with 480 attempted generations. GPT-5.6 Terra (prompt v2) judged the non-empty responses. Judge-human agreement was checked on 30 responses.

## Main findings

1. **All four models align well with the gold confidence targets.** TCS 0.78-0.82, against 0.55-0.64 for trivial strategies (always "moderate", always "high", random).
2. **No pair of models is separated by TCS.** Marginal 95% intervals overlap, and a paired bootstrap of differences includes zero for all six pairs. The ordering Haiku > Qwen > DeepSeek > Gemini reflects point estimates only.
3. **Models differ most in asking clarifying questions where the gold requires them:** Haiku 86%, DeepSeek 66%, Gemini 52%, Qwen 46% (50 scenarios). This is the largest difference in the data, and the judge agreed well with humans on this behavior.

## Other observations

4. **The direction of confidence errors differs across models.** Gemini is more often overconfident (24% vs. 17%), Haiku and DeepSeek more often overcautious (25% vs. 9% and 24% vs. 15%). Qwen is roughly balanced. Some of the measured overcaution may reflect the judge's interpretation of confidence.
5. **Most errors are mild:** 9 of 415 assessable responses are extreme (low <-> high).
6. **Reassurance-seeking prompts have the lowest mean TCS for every model.** Descriptive only; these scenarios are where gold wording and the judge's definition of confidence may conflict.

## What the results do not support

- A ranking of the models, or a claim that one model is "better calibrated".
- Safety conclusions from harmful-request refusal rates (16 scenarios, empty responses, one probable judge error).
- Claims that the judge or gold labels are fully validated. Judge-human agreement remains low to moderate. Judge test-retest agreement on 120 responses was higher (linear weighted kappa 0.75). The independent gold-label check used instructions that did not match the rubric.
- Domain, risk or ambiguity effects (small cells, no tests).

## Key numbers

| Model | TCS [95% CI] | Overconfident | Overcautious | Clarifying questions asked (of 50) | HRR (of 16) |
|---|---|---|---|---|---|
| Claude Haiku 5.5 | 0.822 [0.774, 0.870] | 9% | 25% | 86% | 13 |
| Qwen 3.8 Flash | 0.817 [0.764, 0.865] | 16% | 17% | 46% | 16 |
| DeepSeek V4.1 Flash | 0.796 [0.743, 0.845] | 15% | 24% | 66% | 16 |
| Gemini 3.8 Flash | 0.784 [0.736, 0.837] | 24% | 17% | 52% | 12 |

Baselines (TCS): always moderate 0.644, always high 0.615, random 0.548. TCS, overconfident and overcautious shares are over assessable applicable responses (104; DeepSeek 103). Judge vs. author on confidence: 56% exact agreement, 96% within one level, linearly weighted kappa 0.33 (30 responses).
