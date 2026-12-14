# M3 raw quality collection — implementation checkpoint

## 14/12/2026 — all four full collections exported; current scores run_v3

G256full60 completed,61 native rows including warmup. Immutable archiveSHA
`727307b12caa9a2605abe5a82040a5e02137f8af9a85286095c958166385dbc3`,
raw audit/README `results/m3_quality_npu_g256_20261214/`.48observedEOS/12ambiguous
boundary outcomes, WAITING0, peak5037162496bytes/66.538C. Before/after policies
and independent live sysfs read agree; no collector/native job remains.
No pilot substitution or rerun was needed. Do not restart completed collection.

All4×60=240 answers are preserved. New sources_v3 manifest and fresh run_v3 use
the same frozen scorer/official references. Automatic coverage55/60 per format,
220items total; original three model summaries match run_v2 exactly. Denominators
checked: IFEval15prompts/20constraints each. Previous exports remain unchanged.
G256 strictnumeric0/10 is format/cap-sensitive:0extractable final numbers,
4missingmarkers/5literalplaceholders/5capped numeric answers; do not claim it is
pure math failure. See format_diagnostics_v3.json and run_v3/README.md.

M3 remains OPEN for documented content/TruthfulQA/faithfulness review and
independent-review gates, then final integration/handoff. M1/M2 already technically
closed in their registered scope; no M4 job or new slide work was started.
The user requested deletion of the continuation schedule; it remains deleted.
No new periodic automation or board job is authorized by this status export.

## 14/12/2026 — W8full audited, G256full running, official automatic metrics available

W8full60 completed and raw replay passed:51 observedEOS,9 ambiguous boundary
outcomes, WAITING0, peak4750573568bytes/66.538C. Policies/live sysfs unchanged,
native processes ended before G256pilot. ArchiveSHA
`b61604830569b965e8d0985c93ca5ce2d5e7e7450a1070e1e070058643cef542`,
evidence `results/m3_quality_npu_w8_20261214/`.

G256pilot4IDs also completed and passed raw replay/manual collection review:
four observedEOS151645,WAITING0,valid VietnameseUTF8, exactcounts/settings,
peak5046796288bytes/62.846C, policies/live sysfs unchanged and processes ended.
ArchiveSHA `2412c8fc99bee0f885d8c2c37391cac2d6e094877d9f34eb3001f20755b7a891`,
evidence `results/m3_quality_npu_g256_pilot_20261214/`. Pilot acceptance covers
collection mechanics, not correctness of the model's answers.

Fresh G256full60 launched parent2731894, output
`/home/orangepi/slm_codex_runs/20261209/m3_quality_npu_g256_full_v1`, same source/
binary/runtime/inputs/caps as its pilot, original graph2048. Read actual receipt,
native_results.jsonl (61 rows including warmup when full) and process before
another board job. Do not rerun completed configurations or replace full answers
with pilot outputs. Guard and SDK observability limits remain unchanged.

Partial automatic metrics now implemented on HOST for55/60 items per completed
CPUQ8/CPUQ4/NPUW8 collection, in `results/m3_quality_metrics_20261214/run_v2/`.
Numeric/choice rules frozen at7342cd8 before aggregate scoring; official SQuAD
EM/F1 parity104cases passed. ROUGE-L uses pinned0.1.2/stemming on. Official IFEval
strict source revisione6890f85757dd84e27ca6df2dd30651dafad28e0/hash-pinned files,
nullable-union None kwargs removed only, actual15prompts/20instructions. Code
frozen at5f9829a before run_v2. Selected52tests passed including official strict
fixtures. Dependency/source/NLTKdata hashes and per-item outcomes retained.
`benchmarks/prepare_quality_scoring_refs.py` recreates verified public references;
`requirements-m3-scoring.txt` records actual scoring dependencies in the isolated
`outputs/m3_scoring_env`. Original inherited host environment is documented;
clean independent dependency installation has not been audited.

Do NOT interpret low strict numeric scores as pure reasoning accuracy: current
1/10(Q8),3/10(Q4),2/10(W8) are dominated by missing####/literal<final_number>
and caps. All extracted final numbers happened to be correct, but many other
answers do not supply the required final format. Q8eval001 computes18 then prints
the placeholder. No parser/prompt/budget was tuned after viewing scores.
SpanEM0/5 also penalizes sentences/paraphrases; ROUGE is not faithfulness, and
IFEval checks registered constraints rather than every semantic prompt demand.
See README and format_diagnostics.json. No combined overallpercentage or official
MTBench/hallucination/faithfulness score is invented.

Next: when G256full completes, export/hash/raw-audit it, append its immutable
archive to a NEW sources manifest and run the same scorer with official refs in
a fresh run_v3 (preserve run_v1/v2). Then complete a documented bounded content
review/limitations, expose independent-review gate, and prepare M3 handoff. No
M3PASS, merge of unfinished M3 or slide updates are implied by these partial metrics.

## 13/12/2026 14:51UTC — W8 pilot raw mechanics accepted; full60 running

W8 NPU pilot passed raw replay and manual inspection of the four response streams,
including valid Vietnamese UTF8. Three observed EOS151645, one128-token boundary
without EOS remains ambiguous; no WAITING events occurred. Systempeak4766781440bytes,
temperature63.769C, RKNPU and before/after policies verified; separate live sysfs
read agreed and no native/collector process remained. This accepts collection
mechanics, not answer correctness. RawarchiveSHA
`b3846c6e83c023e2a137c697563d8c6129c1bfbf2c408424f82a6d3e607a77d7`,
audit/acceptance README at `results/m3_quality_npu_w8_pilot_20261213/`.

Fresh W8full60 launched, parent2504263, output
`/home/orangepi/slm_codex_runs/20261209/m3_quality_npu_w8_full_v1`, same code/binary
as the pilot. Actual receipt RUNNING with0 native items at the14:51check (hash/load).
While native is running, use native_results.jsonl for progress; completed_ids is
populated only during final postprocessing. Do not start another board workload.
Once complete, preserve archive/hash and replay all60 before scoring. If native
finished all61 rows but postprocessing fails, investigate/replay preserved raw
events first; do not rerun inference merely to fix an export/decoder issue.

Next device work: separate G256 pilot4IDs using the original verified
`models/pinned-w8a8-g256-3b.rkllm`, SHAa50ef33529e21aa96a2ab1d0d575d4fe70a1753467024170c19a5e00074caf7e,
same binary/runtime and context512/per-item caps, then fresh G256full60 after
accepting its pilot. Preserve all EOS/limit/uncertain outcomes and review any new
WAITING behavior rather than inventing native finish reasons.

Scoring can proceed on the host using completed CPU archives while board collection
runs. Keep raw unchanged and declare any removal of terminal EOS text markers
consistently across backends. Verify the registered numeric/choice extraction rules,
official XQuAD/SQuAD EM-F1 normalization, ROUGE-L implementation/configuration and
official IFEval strict checks before reporting them. Pin code/dependency versions,
dataset and raw-archive hashes; retain length-limit items in denominators.
TruthfulQA/faithfulness and local1–10 rubric judgments need explicit methods,
rationales and provisional labels pending independent review. Do not label a
custom60-item rubric assessment an official MT-Bench result or combine incompatible
metrics into an unexplained overall quality percentage. No scoring is implemented
or established by this plan entry.

## 13/12/2026 — Q4full60 audited; resident NPU runner now implemented

Q4full60 completed and its raw replay audit passed. Evidence is in
`results/m3_quality_q4_cpu_20261213/`, archiveSHA
`b1e7d9a1d617908c38099c0f871eb26e17646a97c49624d11129e8586b1f8f5e`.
50EOS/10limit outcomes, native-count deltas0 for all60; peak system3907403776bytes,
temperature58.23C. Independent sysfs read confirmed original frequencies restored
and no collector/server remained. Both CPU formats now have full raw answers;
no task-quality scores are established yet.

Commit6d3979b implements `runtime/rkllm/src/quality_resident.cpp` plus
`benchmarks/collect_npu_quality.py`. Host selected44tests and full native syntax
check passed. It was ARMcompiled/linked on the board with the pinned1.3.1 header
and runtime; separate binary `.../m3_npu_quality_code/quality_resident` SHA
`dcf326033c9748fdd42ee6c0de0e216fac58393a53abd89a5d5503a467998410`.
The runner initializes once, clears KV per item, uses explicit pinned tokenIDs
(no gold), runtime512, topk1/temp0/repeat1.1, naturalEOS and individual output caps.
Raw callback states/tokenIDs/hexbytes and native counters remain unmodified;
NORMAL text is decoded only after joining bytes, with WAITING retained separately.
An owned-process guard covers hash/load/cooldown/inference and cleanup. Seed is
recorded unavailable in this SDK; exact finish reason remains labeled inference.

W8pilot4IDs launched under parent2498287, fresh output
`/home/orangepi/slm_codex_runs/20261209/m3_quality_npu_w8_pilot_v1`, code in
`.../m3_npu_quality_code`, original verified context2048 W8 model hash38fda31f…;
launch/source/binaryhash evidence in `results/m3_quality_preparation_20261209/npu_w8_pilot_launch.json`.
Check actualreceipt/native_results/raw callback streams before full collection.
The receipt's completed_ids is populated during postprocessing after native exit;
while RUNNING, native_results.jsonl shows finished items (including warmup).
No NPU pilot acceptance or full collection is claimed from compile/tests alone.
`benchmarks/audit_npu_quality.py` is ready to replay a completed archive and retain
stop-reason uncertainty; actual SDK pilot behavior still needs review.

## 10/12/2026, 00:25 Việt Nam — Q4 pilot accepted; full60 running

Actual Q4 pilot completed all four IDs and replay audit passed. Three EOS stops,
one length-limit stop (Vietnamese QA), zero native/ID count discrepancies, exact
inputs/settings/no truncation/cache0. Whole-lifecycle peak system3325640704bytes,
temperature57.307C. Frequencyprofile and independent live sysfs read confirmed
restoration, and no pilot/server process remained before launching the next job.
Archive/audit at `results/m3_quality_q4_pilot_20261209/`, SHA256
`28c87d3806c4800146496b45e592d4850263cb07f5de77c4e7156f148c624da9`.

Fresh Q4 full60 run launched at17:23UTC09/12, parent1127749, output
`/home/orangepi/slm_codex_runs/20261209/m3_quality_q4_full_v1`.
Sourceec41f91 unchanged in separate `m3_quality_q4_code`, same60 registered inputs,
naturalEOS/per-item limits and guard. Do not rerun or substitute pilot answers.
Read actual receipt/process before any new board work. No quality scores yet.

`benchmarks/npu_quality_contract.py` and eight tests now specify lossless raw
NORMAL-byte concatenation, separate WAITING bytes/IDs, native-counter preservation,
observed/inferred/ambiguous stop labels and failure rejection. Selected42tests
pass on host. This is a provisional contract, not a native NPU runner or device
validation. The pinned header includes WAITING1 for incomplete UTF8; the repository
demo prints NORMAL text only. Do not append WAITING fragments blindly and duplicate
the following NORMAL text. Actual SDK pilot must establish behavior.
EOS IDs151645/151643 were checked in the pinned generation_config.json; no seed
field was found in RKLLMParam. Future NPU collector must record greedy settings
and seed unavailability honestly, not claim the CPU's seed42 was set on RKLLM.

## Q4 actual pilot launched; NPU quality stop-reason observability

After the NPU context sweep completed, Q4 pilot was launched on09/12/2026 at
16:21UTC, parent1105487, fresh output
`/home/orangepi/slm_codex_runs/20261209/m3_quality_q4_pilot_v1`.
Code deployed to separate `.../m3_quality_q4_code/benchmarks`, sourceec41f91;
the old Q8 code directory and all completed Q8 evidence remain intact.
Pilot IDs001/016/031/046, warmup256 separate, same registered input dataset and
per-item caps, naturalEOS/greedy/repeat1.1. Check actualreceipt before any new job.
When completed, archive/replay-audit and verify restoration before fresh Q4full60.

Inspection of the pinned RKLLM1.3.1 public header finds only callback states
(NORMAL/WAITING/FINISH/ERROR), token_id/text and performance counters; `RKLLMResult`
does not expose a separate finish_reason field. A native resident-quality runner
must retain raw callback states/text bytes/token IDs and distinguish observed EOS
IDs, inferred EOS below the cap, and ambiguous EOS-versus-limit at the cap.
Do not label an inferred reason as directly reported by the SDK. Probe the actual
runtime in a separate pilot before accepting NPU quality collection. Preserve
UTF8 byte fragments losslessly (e.g.hex) rather than assuming each token callback
is independently validUTF8. None of these proposed NPU-quality mechanisms has
been implemented or device-tested yet; no new quality score is established.

## Full Q8 raw collection completed; comparison formats remain

All60 Q8 answers have been collected and raw-audited, retained at
`results/m3_quality_cpu_20261209/` (commit55e399c). No quality scores yet.
There are47 EOS and13 length-limit stops; retain all60 for scoring.

The rubric also requires Q4 quality relative to Q8. The collector now accepts
`--quantization Q4_K_M` with the pinned Q4 hash, preserving Q8 as the default.
Selection/rejection tests cover both hashes, missing/duplicate/unknown models.
This update has NOT been deployed or executed for Q4. Deploy it to a new board
code directory and record new hashes; preserve the old Q8 deployed source and
receipts. Run a separate Q4 pilot before fresh full60 collection when the board
is free. NPU W8/G256 resident-quality collectors and verified scoring also remain.

## Actual board pilot completed 09/12/2026, about 12:21 UTC

The four registered pilot IDs (one per category, including Vietnamese QA) completed
with natural EOS, zero emitted-ID/native-count discrepancies, exact prompt counts,
no truncation and no prompt-cache reuse. Native generation settings confirm
temperature0 / seed42 / repeat1.1 / ignoreEOSfalse / registered per-item limits.
Raw replay audit passes. Whole-lifecycle peak system-used4669067264bytes,
temperature61C; the frequency profile and an independent post-job sysfs read
confirm restoration. No correctness or faithfulness scores have been assigned.

Preserved pilot archive and audit: `results/m3_quality_pilot_20261209/`.
Archive SHA256 `5107891ab69b99aeacfef3b2a0715c0ec364fc1dd4cb3528de49c536472aa1fe`.
`benchmarks/audit_cpu_quality.py` reproduces the raw-stream checks without
extracting or modifying the archive. Deployed code hashes match host source in
`results/m3_quality_preparation_20261209/deployed_source.json`.

After accepting this collection pilot, the fresh full60 run was launched at
`/home/orangepi/slm_codex_runs/20261209/m3_quality_cpu_full_v1`. Check actual
`receipt.json`, owned processes and launcher log; do not start a duplicate or
compile/transfer/benchmark NPU while this board workload is active. When finished,
collect a separate immutable archive, verify all60 IDs and restoration, then score
only verified metrics. Preserve partial failures and investigate before any new
attempt. The pilot's four answers are not substituted into the full60 run.

The paragraphs below retain the implementation and pilot protocol history;
the actual board status above supersedes their former not-yet-deployed wording.

Branch: `feat/m3-quality-collection`. No quality model execution or scoring has
been performed on this branch. The board is reserved for the context sweep.

`benchmarks/quality_collection_contract.py` implements the pure request and SSE
contracts. Nine tests cover gold exclusion, registered limits and language mix,
natural EOS (including an empty answer), output-limit outcomes, raw text/token
preservation, count discrepancies, missing final events, and truncation.
The selected contract/regression suite passes 29 tests. These synthetic fixtures
do not certify the actual pinned server's EOS or final-event behavior.

The resident CPU collector is now implemented in `benchmarks/collect_cpu_quality.py`.
Four additional tests cover tokenizer-before-generation, raw event/answer storage,
attached-child-only guard termination, prevention of spawn after guard failure and
sensor failure. The selected suite passes 33 tests. This is host validation;
the collector has not yet been deployed or run against the actual server.

Its protocol is to acquire the
shared board lock before hashing/loading; check server/model/tokenizer hashes;
verify each rendered prompt with the server tokenizer. Use the pinned Q8 model,
context 512, strict eight cores, cap 1.2 GHz and poll 0. Apply the 80 C / 6.5 GB SI
guard throughout loading, cooldown and inference, sampling at 50 ms with ZRAM at
0.5 s. Warm up separately, then preserve each ID's raw events, answer, tokens,
native count, stop reason and output limit. Restore and independently verify CPU
frequencies after cleanup. Keep partial attempts and use fresh output paths.

Invoke on the board with `python3 -m benchmarks.collect_cpu_quality --server ...
--models .../board_models.json --inputs .../quality_inputs.jsonl --warmup .../prompt256.json
--out <fresh-path> --pilot-ids eval_001 eval_016 eval_031 eval_046` first. The warmup
must be the separate pinned 256-token performance prompt, not a quality item.
Inspect actual final events before launching a fresh full run without `--pilot-ids`.
`PILOT_COMPLETED` and `RAW_COLLECTION_COMPLETED_UNSCORED` are distinct states;
neither claims scientific acceptance or scores. A failed attempt remains partial.

Pilot the real stream before all 60 IDs. A natural EOS can account for a native
count versus emitted-ID difference; retain both counts and inspect actual raw
events rather than changing counts to agree. Empty answers and length stops are
quality outcomes, while prompt truncation, wrong input counts and missing final
events are infrastructure failures. The current contract rejects missing native
counts. Inspect stop fields against the pinned server before marking the pilot
accepted; retain the complete final event even if schema adaptation is needed.

After CPU pilot acceptance, collect the registered 60 IDs (10 VI / 50 EN), then
NPU W8 and G256 using verified original context-2048 artifacts and a separately
validated resident quality runner. Performance's `ignore_eos=true` runner cannot
serve as the quality runner. Do not feed gold into requests. Only implement and
report metrics after verifying their scoring definitions. No quality score,
faithfulness score or M3 completion is established by this preparation.
