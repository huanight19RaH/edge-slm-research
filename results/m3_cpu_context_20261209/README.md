# CPU context sweep — completed raw evidence, 09/12/2026

All eight cases completed: input 512/1024/2048/4096 × Q4_K_M/Q8_0.
Each has one excluded warmup and five measured runs (48 total, 40 measured).
Input includes ChatML; 128 output tokens are reserved separately. This is the
synthetic repeated-prompt performance experiment, not a quality evaluation.

The immutable compressed raw export contains 181 files, including final receipt,
configuration/model hashes, server logs, 48 event streams, per-run telemetry and
CPU observations, frequency restoration profiles and whole-case ambient traces.
The original bytes remain on the board. SHA256:
`3aecd74417d8d7bb77f79813d3e2e48b96c1af199965fb0ce446e4808681429d`.

Reproduce the audit and summary with:

```powershell
python -m benchmarks.audit_cpu_context_sweep --archive results/m3_cpu_context_20261209/m3_cpu_context_v1.completed.tar.gz --out results/m3_cpu_context_20261209
```

The audit verifies all measured/warmup indices, 128 individual token events,
exact input and output counts, no prompt truncation/cache reuse, all eight pinned
cores from raw observations, resource guards, ZRAM evidence and per-case CPU
frequency restoration. Raw event timestamps independently reproduce TTFT and
intertoken throughput. `summary.csv` reports five-run means and sample standard
deviations. This is a reproducible audit by the implementing agent, not external
scientific review.

At the post-job check (12:12 UTC), no sweep/server process remained and an
independent sysfs read confirmed restored frequencies: policy0 min=max1800000kHz;
policy4/6 min408000,max2256000kHz. These values were checked before starting the
separate quality pilot, which applies its own temporary cap.

| Input | Q4 TTFT (s) | Q8 TTFT (s) | Q4 intertoken (tokens/s) | Q8 intertoken (tokens/s) |
|---:|---:|---:|---:|---:|
|512|33.38|20.68|4.30|3.58|
|1024|68.55|43.02|3.81|3.26|
|2048|143.60|92.80|3.03|2.70|
|4096|315.77|210.14|2.17|1.99|

Longer input delays the first token and slows generation on this workload.
Q8 starts responding sooner; Q4 generates the remaining tokens faster here.
These are controlled CPU results with a 1.2GHz cap, not maximum board speed.

Requested context capacities 640/1152/2176/4224 were padded by the actual server
to slot capacities 768/1280/2304/4352. Both are recorded rather than assuming the
requested value equals allocated capacity. RSS and system memory have different
accounting scopes; Q8's RSS is non-monotonic and grows sharply at 4096, while
system-used memory changes much less. No fit is presented as isolated KV memory.
The 36KiB/token FP16 payload is theoretical; cache dtype and isolated allocator
usage are not certified by these logs. Swap/ZRAM and system noise must be retained
when interpreting the memory curve. The 6.5GB SI guard applies to system-used
bytes, not to a process's mapped RSS. NPU context and task-quality evidence remain
outstanding; this CPU experiment alone does not complete M3.
