# Full60 CPU Q8 raw quality collection — 09/12/2026

All 60 registered items completed in one fresh resident-model run, separately
from the four-item pilot. This preserves the registered mix: 15 per category,
10 Vietnamese and 50 English. No reference/gold was included in model requests.

Raw archive SHA256:
`3f0c022b3eb9412e6e23e4577b460f116e28c50ad66a411b001b04c273299e51`.
The archive retains answers, complete SSE events, native final events, continuous
lifecycle telemetry, server logs, pinned source/model/input identities and
frequency restoration evidence. No extraction is required for replay:

```powershell
python -m benchmarks.audit_cpu_quality --archive results/m3_quality_cpu_20261209/m3_quality_cpu_full_v1.completed.tar.gz --sha256 3f0c022b3eb9412e6e23e4577b460f116e28c50ad66a411b001b04c273299e51 --out <new-audit.json>
```

Audit confirms 60 unique IDs with the exact input counts, no truncation, no
prompt-cache reuse, greedy/seed42/repeat1.1 settings and natural EOS enabled.
All 60 native output counts match emitted token-ID counts. There were 47 natural
EOS stops and 13 output-limit stops. Limit stops are preserved outcomes; their
answers may be incomplete and must not be silently discarded from scoring.

Peak whole-lifecycle system-used memory: 5245251584bytes (4.885GiB), below the
6.5GB SI guard. Peak temperature: 62.846C. CPU used eight strictly pinned workers
with a 1.2GHz cap and poll0. After completion, both the stored profile and an
independent live sysfs read confirmed the original CPU min/max frequencies were
restored. No collector or server process remained at the post-job check.

This establishes complete, internally replay-audited **raw answers**, not model
quality scores or independent scientific acceptance. Numeric/choice/EM-F1/ROUGE
and instruction-following evaluation still require verified scoring rules.
Faithfulness must be judged against source passages; XSum references may contain
entities absent from the supplied passage. NPU answers are not collected yet.
