# W8 resident NPU quality pilot — collection protocol accepted,13/12/2026

All four registered pilot IDs completed with exact input counts and individual
caps, correct RKNPU device evidence, pinned original context2048 W8 graph/runtime
and the separate resident-quality binary. Raw replay audit passed. ArchiveSHA256:
`b3846c6e83c023e2a137c697563d8c6129c1bfbf2c408424f82a6d3e607a77d7`.

Three answers include observed EOS ID151645. The Vietnamese QA item reached128
callbacks without an observed EOS; it remains `limit_or_eos_at_limit` because
SDK1.3.1 has no explicit finish_reason. No WAITING callback occurred in this pilot;
the handling of future WAITING events remains subject to review. All NORMAL byte
streams decode as valid UTF8, including Vietnamese; raw hex/text/IDs are preserved.
The SDK generate counter is one below the NORMAL-token count here, matching the
performance pilot's convention. Neither counter is rewritten.

Peak system-used4766781440bytes, temperature63.769C. Stored before/after CPU
policies and a separate live sysfs read agree; no collector/native process remained
before the next job. Seed is recorded unavailable, with explicit greedy/topk1,
temperature0/repeat1.1/naturalEOS settings in source and receipt.

This accepts **raw collection mechanics**, not the correctness of the answers or
the entire NPU-quality benchmark. Vietnamese output is coherent UTF8 but can be
factually wrong or incomplete. Raw text retains literal EOS markers such as
`<|im_end|>`; any later scoring cleanup must be declared and applied consistently
to all backends, while keeping these raw answers unchanged. No quality score or
faithfulness judgment is established by this pilot.
