# M3 raw quality collection — implementation checkpoint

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
(NORMAL/FINISH/ERROR), token_id/text and performance counters; `RKLLMResult`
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
