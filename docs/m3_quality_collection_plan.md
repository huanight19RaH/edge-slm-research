# M3 raw quality collection — implementation checkpoint

Branch: `feat/m3-quality-collection`. No quality model execution or scoring has
been performed on this branch. The board is reserved for the context sweep.

`benchmarks/quality_collection_contract.py` implements the pure request and SSE
contracts. Nine tests cover gold exclusion, registered limits and language mix,
natural EOS (including an empty answer), output-limit outcomes, raw text/token
preservation, count discrepancies, missing final events, and truncation.
The selected contract/regression suite passes 29 tests. These synthetic fixtures
do not certify the actual pinned server's EOS or final-event behavior.

Next, implement the resident CPU collector around these contracts. Acquire the
shared board lock before hashing/loading; check server/model/tokenizer hashes;
verify each rendered prompt with the server tokenizer. Use the pinned Q8 model,
context 512, strict eight cores, cap 1.2 GHz and poll 0. Apply the 80 C / 6.5 GB SI
guard throughout loading, cooldown and inference, sampling at 50 ms with ZRAM at
0.5 s. Warm up separately, then preserve each ID's raw events, answer, tokens,
native count, stop reason and output limit. Restore and independently verify CPU
frequencies after cleanup. Keep partial attempts and use fresh output paths.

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
