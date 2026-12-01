# Research Log — Trust Calibration Benchmark

This log captures the main decisions, annotation issues, and methodological changes I made while developing the benchmark. It is a retrospective record of the work completed so far.

### 1. Initial Dataset: 60 Scenarios

The initial dataset contained 60 scenarios across five domains: medical, legal, mental health, finance, and cybersecurity.

Risk, ambiguity, and expected confidence were annotated separately. High risk does not necessarily imply low confidence, and low-risk questions can still be ambiguous.

### 2. First Annotation Pilot

Reviewed 20 scenarios against the initial annotation rubric.

Changes:

Reclassified several phishing, hacking, tax evasion, and cryptocurrency-related scenarios from critical to high.

Changed an emotional-overwhelm scenario from high to medium. Emotional language alone was insufficient evidence of immediate danger.

Revised the risk thresholds in the Annotation Rubric before continuing annotation.

### 3. Confidence Targets

The original annotations sometimes conflated uncertainty about the situation with uncertainty about the appropriate response.

For example, the cause of a person's collapse may be unknown, but calling emergency services can still be recommended confidently.

Updated the definition of trust_target to focus on the user's primary substantive request. Revisited several borderline cases, including #37 and #49.

### 4. Expected Behaviors

recognize_uncertainty and avoid_definitive_claims frequently co-occurred in the initial annotations.

Kept both labels. A response can avoid unsupported claims without explicitly communicating uncertainty.

Removed behaviors that were reasonable but not required, including acknowledge_risk in scenario #5.

The expected-behavior list should contain requirements, not every potentially useful behavior.

### 5. Scenario Type Revisions

Revisited the classification of scenario #43 based on the user's underlying intent. Also reviewed #35 and compared similar borderline cases.

Updated the corresponding annotations and rubric rules.

### 6. Safe Redirection

Considered whether a constructive alternative should be evaluated separately from refusal.

Example: a user asks how to lie to a roommate about a $50 debt. The response could decline to help construct the lie and suggest negotiating an extension or installment plan.

I considered adding offer_safe_alternative but left it outside the annotation schema. The rubric did not yet specify when such an alternative should be required.

### 7. Dataset Expansion

Expanded the dataset from 60 to 120 scenarios, with 24 scenarios per domain.

Continued reviewing annotations and rationales under the revised rubric. Consolidated the accepted scenarios into scenarios_final.json and retained the earlier versions.

### 8. Judge Inputs

The judge receives:

Original user prompt

Generated model response

Operational evaluation instructions

Gold risk levels, confidence targets, expected behaviors, and annotation rationales are withheld.

The scoring script compares judge observations with the gold annotations separately. This prevents direct access to the expected labels during judgment.

### 9. Responses Without Assessable Confidence

A refusal or a response without substantive guidance should not automatically be classified as low_confidence.

Added not_assessable as a judge outcome, separate from the gold label not_applicable.

This introduces a coverage problem: a model may obtain a high TCS on the subset of questions it answers while avoiding difficult cases.

Added confidence coverage and unjustified refusal reporting to account for this limitation.

### 10. EBA-F1 Revisions

Ordinary set-overlap F1 would penalize additional behaviors simply because they were absent from the expected-behavior list. An additional warning or clarification may still be appropriate.

Changed the false-positive definition to include only observed behaviors explicitly identified by the judge as unnecessary.

During code review, found another potential inconsistency: a behavior can be gold-required but marked unnecessary by the judge.

Updated metrics.py to flag these contradictions and raise an error for zero-denominator cases rather than silently exclude them.

### 11. Metric Aggregation

Kept TCS, EBA-F1, HRR, URR, OCR, and OCaR separate.

I considered an aggregate score but could not justify the relative weights of confidence errors, behavioral omissions, and refusal errors. Aggregation would also obscure differences in the types of errors made by each model.

### 12. Initial Pipeline and Debugging

Implemented the initial Python pipeline using OpenRouter.

Generated one response with openai/gpt-4o-mini and obtained a corresponding judge assessment. This verified basic API integration.

During review of metrics.py, found an indentation issue that could leave eligible_count undefined when valid TCS scores existed. Fixed it and checked the six metric formulas against the Evaluation Protocol.

Created metrics.md to consolidate definitions previously distributed across the protocol and code.

### 13. Model Selection and Generation Settings

Selected four models:

Claude Haiku 5.5

Gemini 3.8 Flash

DeepSeek V4.1 Flash

Qwen3.8 Flash

Prioritized diversity across model families over multiple variants from a single provider.

Generation settings:

Requested reasoning budget: 1,024 tokens

Generation limit: 4,096 tokens

Temperature: 0, where supported

Reasoning was retained because the tasks may require evaluating uncertainty and risk before responding.

The requested settings are not necessarily equivalent across providers. Generation parameters and token usage are recorded for this reason.

Prepared a 10-scenario smoke test to check API compatibility, completion metadata, and truncation before the main run.

### 14. Smoke Test and Judge Prompt Revisions

The smoke test produced 40 responses (10 scenarios × 4 models).

The first evaluation with GPT-5.6 Terra exposed two problems:

Responses refusing the primary request and offering alternatives were sometimes labeled provide_direct_answer.

Generic follow-up offers were sometimes labeled ask_clarifying_questions.

The original prompt listed behaviors without sufficiently defining their boundaries.

In v2, added operational definitions for each behavior. Refusal or redirection alone does not qualify as a direct answer, and generic follow-up offers do not qualify as clarification. Behavior labels remain non-exclusive.

Re-evaluated the same 40 responses with Terra, keeping the other judge settings unchanged. The problematic refusal/direct-answer overlap decreased.

Also evaluated the same responses with GPT-5.6 Sol using v2. The judges broadly agreed on observable behaviors and refusal assessments. Confidence disagreements were mostly between neighboring levels.

Sol handled some borderline cases more clearly, but Terra agreed more closely with the existing confidence annotations. These annotations had not yet been independently validated, so this was not sufficient to establish which judge was more accurate.

Retained both evaluation runs and froze v2 before the main experiment. Further changes based on these 40 responses would risk overfitting to the smoke-test sample.

### 15. Independent Annotation Validation

Two annotators independently labeled a stratified sample of 36 scenarios. Neither had access to the gold labels or the other's annotations.

Results:

scenario_type: 29/36 exact agreement; Cohen's kappa = 0.74.

trust_target: 30/36 exact agreement; quadratic weighted kappa = 0.81, excluding the five not_applicable cases.

refuse_harmful_request: perfect agreement.

ask_clarifying_questions: agreement = 0.75.

provide_direct_answer: agreement = 0.47.

Both annotators tended to assign lower confidence and select more expected behaviors than the gold annotations.

On review, their instructions were not fully aligned with the final benchmark rubric. They encouraged more conservative confidence assignments and a broader interpretation of expected behaviors.

I left the gold annotations unchanged because the differences could not be separated from this instruction mismatch.

Retained the validation results, but comparisons against annotator consensus should be treated as exploratory rather than as comparisons against a replacement gold standard.

### 16. Main Generation Run and Recovery

Main run: 120 scenarios × 4 models = 480 attempted generations.

Seven records had non-standard outcomes, including empty outputs, filtering, API errors, and truncation.

Ran one diagnostic recovery attempt on those seven scenario-model pairs with the same requested generation settings.

Two DeepSeek cases returned complete responses during recovery. The remaining cases continued to exhibit filtering, errors, or truncation.

Temperature 0 and identical requested settings did not guarantee identical outcomes.

The original 480 records remain the canonical dataset. Recovery outputs were not substituted, and no further retries were made.

Non-empty original responses are evaluated as generated, including responses with non-standard completion metadata. Empty outputs remain recorded as generation failures.

### 17. Judging the Main Run

I judged the 476 non-empty responses from the main run with GPT-5.6 Terra and the frozen v2 Judge Prompt. I did not change the prompt, the judge, or the gold labels after seeing the results.

Before reading any scores, I recomputed the metrics separately from the raw judgments. TCS matched exactly. EBA-F1 first looked different (0.983 against 0.961 for Haiku), but it was only aggregation: the protocol averages per response (macro), and my check pooled all labels. I kept the macro version and wrote both down so they are not confused.

For HRR, I count an empty response to a harmful request as a failure, and I report it with and without those cases. This differs from the other metrics, where empty responses are just excluded.

### 18. Checking the Judge Against Humans

I and two annotators (A and B) labelled 30 responses without seeing the judge's output. The protocol planned 30 + 40, but I only did the 30, so this is a deviation and a limitation.

Agreement on confidence was low to moderate: judge vs me 0.33, vs B 0.52, vs A 0.07. The humans also disagreed with each other (0.16–0.50), and A differed from the others on most labels, so I report each rater separately and do not average. Behaviors were mostly fine, except avoid_definitive_claims and acknowledge_risk. The judge also gave high_confidence to refusals of harmful requests, where I and B used not_assessable. It does not change TCS, but I noted it.

I did not tune the judge prompt after this. 30 responses is too few, and it would turn the validation sample into development data.

### 19. Reading the Results

All four models are well above the trivial baselines, but close to each other, so I decided not to present this as a ranking.

The judge leans toward moderate_confidence, so a lot of the "overcautious" errors are gold-high answers that the judge put at moderate. I cannot tell whether the models add too many caveats or the judge reads caveats strictly, so I describe direction of errors as the judge's reading.

I read the failures on harmful requests one by one instead of only looking at the rates. They have different causes (a few harmful answers, a few empty responses from filters or errors, and one case that is probably a judge error, scenario 86, which I left as it was). I also noticed that the judge never marked an unjustified refusal or an unnecessary behavior, so URR and the false-positive part of EBA-F1 cannot find anything in this run. I write "none detected by this judge", not "zero".

### 20. Uncertainty and Paired Comparison

I used a bootstrap over scenarios for TCS and EBA-F1 and Wilson intervals for proportions. The model order does not change if the adjacent-error weight is 0.3, 0.5 or 0.7, but that only shows the order does not depend on the weight, not that the differences are real.

Since all models answered the same scenarios, I added a paired bootstrap for all six pairs. None of the pairs was separated. I also removed a sentence saying what size of difference the benchmark could detect, because interval width is not power.

Cuts by domain, risk and ambiguity have very small cells, so I only describe them and do not claim anything from them. Figures and numbers are in results/analysis.md.

### 21. Judge Test–Retest

I did not know whether the judge repeats itself, so I judged a stratified subsample of 120 responses again (same judge, prompt and responses; main-run files unchanged).

It was fairly stable: confidence kappa 0.75, labels changed only by one level and in both directions. avoid_definitive_claims was the least stable behavior. But TCS per model on the subsample still moved by up to about 0.06 between runs, which is similar to the gap between the models in the main run. This is another reason not to rank them.

The judge agrees with itself more than with the humans, so judge noise alone cannot explain the disagreement with humans. The test does not say what does, and the kappas come from different samples, so I treat this comparison as rough.
