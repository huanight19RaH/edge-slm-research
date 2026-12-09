# M3 raw quality collection — implementation checkpoint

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
