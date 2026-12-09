# NPU context evidence — partial sweep, 09/12/2026

W8A8 input512/context640/output128 completed one warmup and five measured runs
using the separately compiled M3 ARM binary and the context4608 graph.
Raw archive SHA256:
`1e24be79bc959ce21d26fa70a43e34b9a864ca76ff19898b3e343dd9d06f73c9`.

`w8_p512_audit.json` replays all six streams, checks exact input512 and128 token
callbacks, no reported run failures, pinned graph/runtime/binary/prompt hashes,
RKNPU driver use and resource telemetry. Median measured TTFT3.6136s and
intertoken throughput6.0668tokens/s. Whole-process peak RSS3.1272GiB and
system-used4.3690GiB; peak temperature66.538C. These memory peaks include model
initialization, cooldown and warmup, not just measured generation windows.

The SDK reports127 generation tokens while the callback stream contains128
tokens. Both raw counters are retained; the first callback/TTFT and subsequent
127 intervals define the reported intertoken throughput. No counter is rewritten
to manufacture agreement.

Reproduce the audit without extracting the archive:

```powershell
python -m benchmarks.audit_npu_context --archive results/m3_npu_context_20261209/m3_npu_context_w8_p512_v1.completed.tar.gz --sha256 1e24be79bc959ce21d26fa70a43e34b9a864ca76ff19898b3e343dd9d06f73c9 --out <new-audit.json>
```

The other seven model/input cases are running sequentially under a separate
parent receipt, `/home/orangepi/slm_codex_runs/20261209/m3_npu_context_remaining_v1/sequence_receipt.json`.
Do not treat this first completed case as a complete NPU sweep or M3 acceptance.
The parent preserves this pilot and does not rerun it. SIGTERM/SIGINT requests
stop after the current guarded wrapper completes; the coordinator never kills a
wrapper alone or bypasses its shared device lock and native-process guard.

This is a fixed-output synthetic performance experiment with ignoreEOS enabled,
not task quality. CPU and NPU TTFT boundaries differ (HTTP versus native callback).
Raw replay is internal verification, not external scientific review.
