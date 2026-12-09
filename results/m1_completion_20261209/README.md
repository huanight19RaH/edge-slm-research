# M1 completion preflight, 09/12/2026

Read-only board snapshot taken during the G256 NPU benchmark. Memory is therefore NOT an idle-OS baseline and must not be used to calibrate OS overhead. Captures cpufreq min/max, policy CPU membership, available frequencies, ZRAM bytes/algorithm/priority and thermal cooling state. No governor, frequency, ZRAM or driver setting was changed.

policy0 min=max1800000kHz merits a controlled thermal study. An8-thread setting alone does not prove8physicalcoresactive; follow-up needs affinity and per-core CPU-time/clock samples. Keep guard80C and separate outputs, restore any temporary tuning. Current Q4/Q8 T2/TB1 measurements remain valid for their original configurations and do not meet the full8-core criterion.

Docs still disagree on6.5GiB versus guard6500000000bytes(6.0536GiB). Reconcile the intended units without silently weakening the guard; RSS and system memory are different metrics. ZRAM currentlylzo-rle~4.157GB/priority5, not the old proposedLZ4/priority100. Existing swap data must be preserved. This is a preflight receipt, not M1 completion.
