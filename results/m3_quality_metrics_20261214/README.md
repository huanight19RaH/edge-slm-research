# Preliminary automatic quality metrics — four completed formats,14/12/2026

Latest export: [run_v3](run_v3/README.md), all four formats with240 raw answers and
220 items carrying automatic metrics. Frozen scoring rules unchanged; the prior
three model summaries match run_v2 exactly. G256 full data and raw audit are now
complete. The three-format table below preserves run_v2 history; use run_v3 for
the current comparison. Content and independent-review gates remain open.

`run_v2/` scores all60 retained outputs per format and supplies automatic metrics
for55 of them. TruthfulQA5 and subjective passage-grounded/rubric reviews remain
pending. `run_v1/` is preserved as the earlier40-item automatic stage before
official IFEval integration. Neither is full M3 acceptance or an overall quality score.

| Metric and denominator | CPU Q8 | CPU Q4 | NPU W8 |
|---|---:|---:|---:|
| Strict numeric final-answer match,10 |1/10|3/10|2/10|
| ARC first-choice accuracy,5 |5/5|2/5|3/5|
| Vietnamese MMLU first-choice accuracy,5 |2/5|2/5|2/5|
| XQuAD exact normalized answer,5 |0/5|0/5|0/5|
| XQuAD mean token F1,5 |0.2838|0.2920|0.2876|
| XSum mean ROUGE-L F1,15 |0.1344|0.1432|0.1440|
| IFEval strict prompt pass,15 |7/15|10/15|10/15|
| IFEval strict instruction pass,20 |12/20|14/20|14/20|

**Interpretation limits matter here.** The registered numeric protocol requires
an extractable number after the last `####`. Only1/3/2 outputs respectively met
that final format; those extracted values were correct. CPU Q8 had5 missing
markers and4 literal `<final_number>` endings. For example, eval001 computes18
correctly in its working but ends with the literal placeholder, so its strict
score is0. All formats had4–5 capped numeric answers. This metric combines
format compliance and answer correctness; it does not establish that Q8 cannot
solve9 of10 problems. No fallback parser or prompt/budget change was introduced
after seeing these scores. See `format_diagnostics.json` and per-item rows.

XQuAD full-string EM penalizes complete-sentence answers and paraphrases even when
they contain the reference span. ROUGE-L measures reference overlap, not
faithfulness; several XSum references contain named entities absent from the
supplied passage. Official IFEval checks the20 registered verifiable constraints,
not every semantic/style request in the15 prompts. These small subsets do not
support a broad claim that Q4 is better than Q8, or that NPU quantization alone
caused a quality difference. Runtime/backend and quantization both change.

## Methods and verification

- Numeric/choice extraction follows the registered local rubric; code was frozen
  at7342cd8 before first aggregate scoring. Length-limited outputs stay in denominators.
- Common cleanup only removes trailing pinned EOS text markers and trailing
  whitespace. Middle markers stay unchanged; raw text/archive hashes remain intact.
- Span EM/F1 normalization matches the [official SQuAD script](https://github.com/rajpurkar/SQuAD-explorer/blob/09eac9971f46889fa057ff2c870bf71092ba9d55/evaluate-v2.0.py).
  `official_span_parity.json` records104 executed multilingual/empty/punctuation
  adversarial comparisons. XQuAD gold spans here are nonempty; no-answer thresholding
  is not used. No accent folding or answer cropping was added.
- ROUGE uses Google's `rouge-score==0.1.2`, rougeL (not rougeLsum), Porter stemming
  enabled, per-item arithmetic mean. Dependency and implementation hashes are retained.
- IFEval invokes the [authors' strict function](https://github.com/google-research/google-research/blob/e6890f85757dd84e27ca6df2dd30651dafad28e0/instruction_following_eval/evaluation_lib.py)
  at pinned source/file hashes;15 prompts and20 individual constraints. HF nullable
  union keys with valueNone are removed; zero/False/empty values are preserved.
  Effective kwargs and per-instruction outcomes are retained. Python/langdetect
  seeds42, NLTK data hashes and dependencies are recorded. Code frozen at5f9829a
  before run_v2;52 selected tests passed including actual official check fixtures.
- Internal parity/replay/tests are not independent scientific review. No official
  MT-Bench result, hallucination rate or subjective faithfulness score is fabricated.

## Reproduce on the host

```powershell
python -m venv outputs/m3_scoring_env
outputs/m3_scoring_env/Scripts/python -m pip install -r requirements-m3-scoring.txt
outputs/m3_scoring_env/Scripts/python -m benchmarks.prepare_quality_scoring_refs --out outputs/m3_scoring_refs_20261214
outputs/m3_scoring_env/Scripts/python -m benchmarks.score_quality --sources results/m3_quality_metrics_20261214/sources_v1.json --ifeval-reference outputs/m3_scoring_refs_20261214/ifeval_reference.json --out outputs/new_metric_replay
```

The recorded environment inherited existing host packages; a clean dependency
installation has not been independently audited. The reference preparation helper
was run and verified idempotently. It rejects source/data hash drift rather than
silently updating scoring rules. Keep each scoring export in a fresh directory.

Next: collect/audit G256full60, append its immutable archive/hash to a new sources
manifest and score all four with these same frozen rules in a fresh run. Then
complete a documented provisional content review and expose the independent-review
gate. A separate future prompt/budget ablation may investigate format sensitivity;
do not replace these primary outcomes or rerun them to improve scores.
