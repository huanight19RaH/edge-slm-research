# Full60 CPU Q4 raw quality — collected09/12, exported13/12/2026

The registered60 Q4 answers completed in one fresh run, independently of the
pilot. Raw archive SHA256:
`b1e7d9a1d617908c38099c0f871eb26e17646a97c49624d11129e8586b1f8f5e`.
`audit.json` reproduces every answer from its raw SSE stream and checks the exact
60IDs, input counts, no truncation/cache reuse, pinned model/server/input hashes,
greedy/seed42/repeat1.1/naturalEOS settings and per-item limits.

There were50 EOS and10 length-limit stops; all60 native counts match emitted IDs.
Peak whole-lifecycle system-used3907403776bytes, temperature58.23C. Frequency
profile and independent live sysfs read after completion confirmed restoration;
no collector/server remained. The original raw directory remains on the board.

This supplies complete Q4 raw answers alongside completed Q8 answers. Length-limit
outcomes remain included. No quality scores, faithfulness judgments or independent
scientific acceptance are established by the export or internal replay audit.
