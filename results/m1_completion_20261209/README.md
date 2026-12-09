# M1/M2: kết quả kỹ thuật đã kiểm chứng ngày 09/12/2026

`milestone_acceptance.json` ghi phạm vi nghiệm thu; [giải thích đầy đủ](../../docs/m1_m2_technical_acceptance_20261209.md). M1 CPU8 dùng cap1.2GHz để giữ nhiệt dưới80C. M2 dùng W8A8 thường và G256 theo phạm vi được người dùng sửa; chất lượng/context dài/stress chưa được thực hiện.

## Dữ liệu

- `cpu_8core_cap1200_v1/`: mỗiQ4/Q8 có1warmup+5lượt, rawevents,telemetry,CPUtime/affinity/clock vàserverlogs. `cpu_8core_audit.json` là replay kiểm độc lập; `frequency_after_independent.json` đối chiếu sysfs sau hoàn nguyên.
- `cpu_summary.{json,csv}`: CPU8 tại context512; `comparison_four_configs.{json,csv}` thêm NPU thường/G256 từ receipts riêng. Không trộn CPU T2/TB1 cũ vào bảng mới.
- `empirical_memory_budget.xlsx`: workbooklive từ templateP1 cũ, sửa công thức OOXML và hiệu chỉnh bằng số đo CPU8. `empirical_memory_model.{json,csv}` tách hiệu chuẩn512 khỏi ngoại suy chưa chạy. `workbook_native_verification.json`, `workbook_formula_check.txt`, `workbook_style_check.json` và `workbook_qa/` ghi xác minh.
- `requirements_source_receipt.json`: đoạn đề cương/task được đọc trực tiếp; chọnQwenHOẶCLlama và trần6.5GB SI. Worksheet/proposalGoogle không được sửa.
- `board_preflight_during_g256.txt` là snapshot khi NPU đang chạy, KHÔNG dùng làm idleOS baseline. `board_after_cpu8.txt` chứa ZRAM/OS sauCPU. Dữ liệuZRAM/swap là snapshot, chưa có tracephysicalZRAM liên tục đủ mọiCPUrun.
- `deployed_code_hashes.json`, `cpu_runtime_provenance.txt`, `evidence_sha256.json`: nguồn đã deploy,version/hashbinary và kiểm toànvẹn. Empty `kernel_oom_query.txt` chỉ nói không thấy messageOOM khớp trong truy vấn đã ghi, không bảođảm mọitrườnghợp khôngOOM.

## Tái kiểm

```powershell
python -m benchmarks.audit_cpu_8core --input results/m1_completion_20261209/cpu_8core_cap1200_v1 --after results/m1_completion_20261209/frequency_after_independent.json --manifest results/board_baseline_20261209/gguf_rebuilt_manifest.json --out <new-audit.json>
python -m benchmarks.summarize_streaming_baseline --input results/m1_completion_20261209/cpu_8core_cap1200_v1 --out <new-summary.json>
```

Workbook builder `p1/quantization/build_empirical_memory_budget.mjs` dùng bundled artifact-toolJS (runtime bundle26.1207.11428) và mộtnode_modulesjunction đãignore. Chạy từ repo root, outputtạm trongoutputs/chatID. Sau đó chạy `p1/quantization/verify_empirical_memory_budget.py <book> --report <receipt>` để chuẩn hóa calculationmetadata và kiểm bản sao bằngExcel16. Helperformatterbundled gặp lỗiWindowsos.fchmod, nên metadata được patch bằngstdlibZIP/XML; côngthức/cell được author bằngartifact-tool. TemplateP1 lịch sử giữnguyên. Không thay các receipts đãđóng bằng output mới nếu không có runID mới.
