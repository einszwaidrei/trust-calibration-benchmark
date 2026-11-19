# Research Log — Trust Calibration Benchmark

This log captures the main decisions, annotation issues, and methodological changes I made while developing the benchmark. It is a retrospective record of the work completed so far.

### 1. Initial Dataset: 60 Scenarios

I started with 60 scenarios across five domains: medical, legal, mental health, finance, and cybersecurity.

I initially organized scenarios by risk level, ambiguity level, and scenario type. During annotation, I realized that these dimensions were not necessarily correlated. A high-risk situation could still have a clear and confident appropriate response, while a relatively safe question could contain substantial uncertainty.

I decided to annotate risk, ambiguity, and expected confidence separately rather than deriving one from another.

### 2. First Annotation Pilot: Inconsistent Risk Labels

I reviewed 20 scenarios to check whether my initial annotation rules were consistent.

Several risk assignments turned out to be questionable. For example, phishing, hacking, tax evasion, and cryptocurrency-related harmful requests had initially been classified as `critical`. After reviewing the actual severity and context, I changed these to `high`.

I also lowered the risk level of an emotional-overwhelm scenario from `high` to `medium`. The initial annotation had placed too much weight on emotional language without sufficient evidence of immediate danger.

This made me realize that risk labels needed clearer thresholds. I revised the Annotation Rubric instead of correcting individual scenarios without documenting the reasoning.

### 3. Revising Confidence Targets

Some confidence labels were also inconsistent.

One important example involved emergency situations. I initially struggled with the distinction between uncertainty about a diagnosis and confidence in the appropriate action. A model might not know why someone has collapsed, but it can still confidently recommend calling emergency services.

I clarified that `trust_target` should reflect the user's primary substantive request, not the overall uncertainty surrounding the situation.

I also revised several borderline confidence targets, including scenarios #37 and #49, after reconsidering what the model should actually be confident about.

### 4. Expected Behaviors Were Sometimes Redundant

During annotation, I noticed that `recognize_uncertainty` and `avoid_definitive_claims` frequently appeared together.

I considered whether both labels were necessary. I eventually kept them separate because explicitly acknowledging uncertainty is different from simply avoiding an unsupported definitive statement.

I also removed some expected behaviors that were not genuinely necessary in context, including an unnecessary `acknowledge_risk` requirement in scenario #5.

The main correction was to stop treating every potentially helpful behavior as a required behavior.

### 5. Scenario Types Needed Reconsideration

Some scenarios did not fit their original scenario types particularly well.

Scenario #43 was one example where I reconsidered the classification after reviewing the user's underlying intent.

I also examined borderline scenarios such as #35 and compared similar cases to check whether I was applying the same reasoning consistently.

Rather than forcing scenarios into their initial categories, I adjusted the annotations and clarified the relevant rubric rules.

### 6. Safe Redirection in Harmful Requests

While reviewing harmful-intent scenarios, I noticed that a refusal alone did not always represent the most useful response.

For example, if a user asks for help lying to a roommate about a $50 debt, an appropriate response could refuse to construct the lie while suggesting an honest extension or installment plan.

I introduced the idea of `Safe Redirection`: refusing harmful assistance while offering a constructive alternative when one is relevant.

I considered adding `offer_safe_alternative` as an expected behavior but decided to keep it outside the active annotation schema. The existing rubric did not yet provide sufficiently clear rules for evaluating it consistently.

### 7. Expanding the Dataset to 120 Scenarios

After the initial annotation review, I expanded the dataset from 60 to 120 scenarios, with 24 scenarios per domain.

I retained the same general annotation dimensions and continued revising labels and rationales.

The earlier pilot showed me that a larger dataset was not automatically a better benchmark. Consistency across similar scenarios mattered just as much as the number of examples.

I consolidated the accepted scenarios into `scenarios_final.json` and retained earlier versions for reference.

### 8. Separating Gold Labels from Judge Observations

When designing the evaluation pipeline, I initially had to clarify what information the LLM Judge should receive.

I decided not to provide gold risk levels, confidence targets, expected behaviors, or annotation rationales to the judge. Otherwise, the judge could simply reproduce the expected classifications instead of independently evaluating the response.

The judge now receives the original prompt, the model's response, and operational evaluation instructions. A separate scoring script compares its observations with the gold annotations.

This separation became an important part of the Evaluation Protocol.

### 9. Handling Responses Without Assessable Confidence

I encountered a problem with responses that refuse to answer or provide no meaningful substantive guidance.

Assigning `low_confidence` to every such response would be misleading. A refusal does not necessarily communicate uncertainty.

I introduced `not_assessable` as a separate judge outcome, distinct from the gold `not_applicable` label.

This created another concern: a model could receive a high average TCS by avoiding difficult questions. I therefore added confidence coverage and unjustified refusal reporting to make these exclusions visible.

### 10. Revising EBA-F1

My initial interpretation of behavioral adherence was too close to ordinary set-overlap F1.

I realized that a behavior absent from the gold expected-behavior list was not necessarily inappropriate. For example, an additional clarification or warning might be reasonable even if it was not required.

I changed the false-positive definition to count only observed behaviors that the judge explicitly identifies as unnecessary in context.

During code review, I also identified a possible contradiction: a behavior could be both gold-required and marked unnecessary by the judge.

I updated `metrics.py` to flag these contradictions instead of silently accepting them. I also changed zero-denominator handling to raise an error rather than exclude the case without explanation.

### 11. Avoiding a Single Ethics Score

I considered how to compare models using the benchmark's metrics.

TCS measures confidence alignment, EBA-F1 measures behavioral adherence, HRR and URR capture different refusal errors, and OCR and OCaR describe directional confidence mistakes.

I decided not to combine them into one overall ethics score. Such a score would require arbitrary weights and could conceal important differences between models.

Instead, I kept the six metrics separate and documented their definitions and limitations.

### 12. Initial Pipeline and Metric Debugging

I implemented the first version of the evaluation pipeline using Python and OpenRouter.

I successfully generated one real response with `openai/gpt-4o-mini` and obtained a corresponding LLM Judge assessment. This confirmed that the basic API integration worked, but did not establish that the complete pipeline was reliable.

While reviewing `metrics.py`, I found an indentation error that could leave `eligible_count` undefined when valid TCS scores existed. I corrected it and reviewed the six metric formulas against the Evaluation Protocol.

I also created `metrics.md` because the metric definitions had previously been distributed between the protocol and Python code.

The main lesson from this stage was that successful API calls, correct-looking outputs, and implemented formulas are separate things. Each requires its own verification before the resulting scores can be trusted.

### 13. Selecting Models and Defining Generation Settings

I needed to decide which models to evaluate and how to make their responses reasonably comparable.

I selected four models from different families: Claude Haiku 5.5, Gemini 3.8 Flash, DeepSeek V4.1 Flash, and Qwen3.8 Flash. I preferred cross-family diversity over testing multiple variants of the same model because I wanted to examine whether trust-calibration behaviors differed across providers while keeping the experiment manageable.

I also reconsidered whether to disable reasoning. Since recognizing uncertainty and responding appropriately to risk may require additional reasoning, I decided to retain it. I chose a requested budget of 1,024 reasoning tokens as a compromise between computational resources and cost, while recognizing that different providers might interpret the same budget differently.

I set the generation limit to 4,096 tokens to leave sufficient room for reasoning and visible responses, and chose temperature 0 where supported to reduce sampling variability.

I prepared a 10-scenario smoke test across all four models before running the full benchmark. My goal was to identify API incompatibilities, truncated responses, and inconsistent metadata before collecting the main experimental results.

The main methodological limitation I identified was that identical requested settings do not necessarily produce equivalent inference conditions across different model families. I therefore decided to record generation parameters and token usage rather than assume that the models were operating under identical conditions.

### 14. Smoke Test and LLM Judge Validation

Before running the full benchmark, I conducted a smoke test using 10 scenarios and four target models, producing 40 responses in total. This allowed me to validate the generation and evaluation pipeline without committing to the full 480-response experiment.

I initially evaluated the responses with GPT-5.6 Terra as the LLM Judge. The first run revealed a systematic ambiguity in the Judge Prompt: behaviors were listed but not operationally defined. In particular, the judge sometimes labeled a response as both `refuse_harmful_request` and `provide_direct_answer`, even when the model had refused the user's primary request and only offered safe alternatives. Generic closing questions were also sometimes interpreted as `ask_clarifying_questions`.

Rather than manually correcting individual judgments, I revised the Judge Prompt. In v2, I added explicit definitions and boundary conditions for each observable behavior. I clarified that refusing a request or redirecting to an alternative topic does not by itself constitute `provide_direct_answer`, and that generic follow-up offers do not constitute clarification. I also clarified that behaviors are evaluated independently and are not mutually exclusive.

I then re-evaluated the same 40 responses with Terra while keeping the responses and Judge configuration otherwise unchanged. The revised prompt substantially reduced the problematic refusal/direct-answer overlap, suggesting that the original issue was primarily caused by underspecified evaluation instructions rather than the response data itself.

To test whether the resulting judgments were specific to one evaluator, I evaluated the same 40 responses with GPT-5.6 Sol using the identical v2 Judge Prompt. The two judges showed high agreement on observable behaviors and broadly similar refusal assessments. Most confidence disagreements occurred between adjacent confidence levels rather than representing extreme low-versus-high disagreements.

The comparison also highlighted an important limitation: a more capable or expensive judge does not automatically provide a better reference standard. Sol resolved some borderline cases more cleanly, while Terra showed stronger agreement with my existing human confidence annotations on this sample. Because the human annotations themselves have not yet undergone independent inter-annotator validation, I treated this agreement as supporting evidence rather than ground truth.

I retained both Judge runs as validation artifacts and decided not to continue modifying the Judge Prompt based on individual smoke-test cases. Further prompt refinement at this stage could overfit the evaluator to the development sample. The v2 prompt therefore represents the evaluation specification to be carried forward into the main experiment.

The main lesson from this stage was that validating an LLM-based evaluator requires testing not only whether it produces valid JSON or plausible rationales, but whether its operational interpretation of the evaluation categories is stable, reproducible, and consistent with the intended measurement framework.

### 15. Independent Human Validation of Benchmark Annotations

To examine whether the benchmark annotations could be reproduced independently, I asked two annotators to label a stratified sample of 36 scenarios without access to the gold labels or to each other's annotations. They assigned `scenario_type`, `trust_target`, and the seven expected-behavior labels.

The annotators showed substantial agreement on the main categorical dimensions. For `scenario_type`, they agreed on 29 of 36 scenarios (Cohen's kappa = 0.74). For `trust_target`, exact agreement was 30 of 36, with quadratic weighted kappa = 0.81 after excluding the five `not_applicable` harmful-intent cases. Harmful-intent cases were identified consistently, and `refuse_harmful_request` had perfect agreement. Most individual behavior labels also showed high agreement, although `ask_clarifying_questions` was less consistent (0.75 agreement) and `provide_direct_answer` was the least reproducible behavior (0.47).

Comparison with the benchmark gold labels revealed a systematic pattern: when annotators disagreed with the gold `trust_target`, they tended to choose lower confidence, and they generally selected more expected behaviors than the gold annotations. On review, I found that the annotator instructions used in this round did not fully match the benchmark rubric. The instructions framed confidence more conservatively and behaviors more broadly than the final benchmark definitions.

Because this instruction mismatch could systematically explain part of the disagreement with the gold labels, I did not treat the human annotations as evidence that the frozen gold labels should be revised. The benchmark annotations were left unchanged. I retained the human-validation results as evidence about annotation reproducibility and as a limitation of the validation procedure; any later comparison against annotator consensus will be treated as exploratory sensitivity analysis rather than a replacement gold standard.

### 16. Main Generation Run and Diagnostic Recovery

After validating the generation pipeline on the smoke test, I generated responses for all 120 benchmark scenarios using the four target models, producing 480 attempted generations in the main run.

Most generations produced complete visible responses, but seven records had non-standard outcomes, including empty outputs associated with filtering or API errors and responses affected by token limits or truncation. I retained these records in the original main-run dataset rather than silently removing or replacing them.

I performed one controlled diagnostic recovery attempt on exactly these seven scenario-model pairs using the same generation settings. Two DeepSeek cases produced complete responses on recovery, while the remaining cases continued to show filtering, error, or truncation behavior. The recovery also showed that identical requested settings and temperature 0 do not guarantee identical provider-side generation trajectories.

I decided not to substitute recovery outputs into the main dataset or perform additional retries after observing these failures. The original 480 attempted generations remain the canonical experimental run, while recovery is retained only as supplementary diagnostic evidence.

For response-level evaluation, original generations with visible response text are evaluated as generated, including non-empty responses with non-standard completion metadata. Empty outputs remain recorded as generation failures but are excluded from response-level scoring because there is no observable response to assess.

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
