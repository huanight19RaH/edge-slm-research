# Phase 1 — CPU Baseline Deliverables (Phúc)

Thư mục này chứa toàn bộ kết quả và script thực hiện các task giai đoạn **Phase 1 (`P1 · CPU Baseline`)** do **Phúc** phụ trách chính (`P1-01`, `P1-03`).

> Lưu ý quy ước repo: Không commit các tệp trọng số lớn (`.gguf`, `.safetensors`) lên Git. Đường dẫn, kích thước (`bytes` / `GiB` / `GB`) và mã kiểm tra toàn vẹn `SHA256` của các tệp GGUF được ghi đầy đủ trong `results/p1_01_gguf_3b_manifest.json` và `results/checksums.sha256`.

## Cấu trúc thư mục

```text
p1/
├── README.md
├── docs/
│   └── p1_03_memory_budget_assumptions.md   # P1-03: Chuẩn hóa GiB/GB, công thức KV Cache & giả định 8GB RAM
├── quantization/
│   ├── run_p1_01_gguf_3b.py                 # P1-01: Script tải Qwen2.5-3B (rev aa8e725), verify SHA256, convert F16 -> Q8_0 / Q4_K_M + smoke llama-cli
│   └── build_p1_03_memory_budget.py         # P1-03: Script sinh workbook Excel có công thức động, CSV và JSON Memory Budget
└── results/
    ├── checksums.sha256                     # P1-01: File checksum chuẩn sha256sum cho F16 / Q8_0 / Q4_K_M
    ├── p1_01_gguf_3b_manifest.json          # P1-01: Manifest đầy đủ (revision, config, tool version, bytes/GiB/GB, SHA256, smoke check)
    ├── p1_03_memory_budget.csv              # P1-03: Bảng dự toán RAM (512–16384 tokens, KV FP16 & Q8_0)
    ├── p1_03_memory_budget.json             # P1-03: Dữ liệu JSON kèm giả định & ngưỡng an toàn
    └── p1_03_memory_budget.xlsx             # P1-03: Workbook 3 sheet (Assumptions, Memory Budget, Calibration Log)
```

## Tóm tắt kết quả các Task của Phúc (P1)

- **`P1-01` (Hoàn thành):** Chuyển `Qwen/Qwen2.5-3B-Instruct` (`aa8e72537993ba99e69dfaafa59ed015b17504d1`, verify `10/10` SHA256) sang GGUF bằng `llama.cpp b12776` (`e38ea719bd29defbd8e5d11b5e1d799572cea45a`) và kiểm chứng nạp + sinh token thành công qua `llama-cli`:
  - `qwen2.5-3b-instruct-Q8_0.gguf`: `3,285,476,544` bytes (`3.0598 GiB` / `3.2855 GB`), SHA256 `49306458ea69211b84113bb655dc5200060f53f377c2966910d93b45405859ed`
  - `qwen2.5-3b-instruct-Q4_K_M.gguf`: `1,929,903,296` bytes (`1.7974 GiB` / `1.9299 GB`), SHA256 `a88e841c814c2e354b59c8d9a782bc7831fe66ba270826d4f5aaa7ebd74168eb`
- **`P1-03` (Hoàn thành mô hình lý thuyết & workbook):** Chuẩn hóa đơn vị `GiB` (`1024^3` bytes) đối chiếu song song `GB` SI (`1000^3` bytes); trần nghiêm ngặt `6.5 GB` = `6.0536 GiB`. Với KV Cache `FP16` (`36 KiB/token`), `OS idle = 0.55 GiB`, `Runtime scratch = 0.45 GiB`:
  - `Q4_K_M`: `2.8677 GiB` (`ctx=2048`), `2.9380 GiB` (`ctx=4096`), `3.3599 GiB` (`ctx=16384`) — đều **PASS** trần `6.0536 GiB`.
  - `Q8_0`: `4.1302 GiB` (`ctx=2048`), `4.2005 GiB` (`ctx=4096`), `4.6223 GiB` (`ctx=16384`) — đều **PASS** trần `6.0536 GiB`.
  - Sheet `Calibration Log` trong `results/p1_03_memory_budget.xlsx` đã gắn công thức sẵn để Nhật và Hưng điền số đo thực tế trên Orange Pi 5 tại `P1-02`, `P1-04`, `P1-06`.
