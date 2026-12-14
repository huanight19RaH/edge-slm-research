# Four-format automatic metrics — current export

All4×60 raw answers retained;55/60 items per format have automatic metrics.
Same frozen scorer/reference rules as run_v2. Prior three model summaries are
identical to run_v2; `verification.json` records denominator and coverage checks.

| Metric | CPU Q8 | CPU Q4 | NPU W8 | NPU G256 |
|---|---:|---:|---:|---:|
| Strict numeric final match,10 |1/10|3/10|2/10|0/10|
| ARC choice,5 |5/5|2/5|3/5|5/5|
| Vietnamese MMLU choice,5 |2/5|2/5|2/5|2/5|
| XQuAD normalized EM,5 |0/5|0/5|0/5|0/5|
| XQuAD mean token F1,5 |0.2838|0.2920|0.2876|0.2773|
| XSum mean ROUGE-L F1,15 |0.1344|0.1432|0.1440|0.1476|
| IFEval strict prompts,15 |7/15|10/15|10/15|11/15|
| IFEval strict constraints,20 |12/20|14/20|14/20|16/20|

Interpretation and methods are in the parent README. Strict numeric outcomes are
strongly affected by literal placeholders/missing markers and output caps; spanEM
penalizes full-sentence answers. Do not interpret these as isolated math ability
or overall factual correctness. ROUGE is reference overlap, not faithfulness;
IFEval checks the registered constraints, not every semantic requirement.

Remaining: TruthfulQA5 per format, passage-grounded XSum15 per format and explicit
content/rubric/independent-review gates. No aggregate quality percentage, official
MTBench result or full-M3 acceptance is claimed. Raw/capped/ambiguous outcomes are
not dropped. Earlier exports and source manifests remain unchanged.
