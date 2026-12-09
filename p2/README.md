# Phase 2 — NPU & Quantization Deliverables (Phúc)

Thư mục này chứa toàn bộ sản phẩm, script, cấu hình, manifest và bằng chứng cho các task **Phase 2 (`P2 · NPU & Quantization`)** do **Phúc** phụ trách chính (**`P2-01`**, **`P2-03`**).

> Quy ước repo: Không commit tệp trọng số/nhị phân lớn (`.rkllm`, `.safetensors`, `.gguf`) lên Git. Toàn bộ kích thước (`bytes` / `GiB` / `GB`), mã kiểm tra toàn vẹn `SHA256`, cấu hình calibration và log kiểm chứng được lưu đầy đủ trong `p2/results/`.

## Cấu trúc thư mục

```text
p2/
├── README.md
├── datasets/
│   └── calibration_p2_v1.json                 # P2-01: Bộ calibration song ngữ 64 mẫu (CC0-1.0, RKLLM JSON {input, target})
├── docs/
│   ├── p2_01_calibration_report.md            # P2-01: Báo cáo thiết kế bộ calibration & kiểm chứng tách biệt 60 câu eval
│   └── p2_03_rkllm_quantization_report.md     # P2-03: Báo cáo lượng tử hóa RKLLM v1.3.1, blocker W4A16 & kết quả W8A8/G256/G128
├── quantization/
│   ├── build_p2_01_calibration.py             # P2-01: Script sinh calibration_p2_v1.json, verify tokenizer & audit 0-overlap
│   ├── p2_03_calibration_config.json          # P2-03: Cấu hình tham số lượng tử hóa & ma trận dtype trên RK3588S
│   └── run_p2_03_rkllm.py                     # P2-03: Script chạy RKLLM, xác minh blocker W4A16 & đối chiếu manifest 3B
└── results/
    ├── checksums.sha256                       # SHA256 cho calibration_p2_v1.json và các artifact 3B W8A8 / W8A8_G256 / W8A8_G128
    ├── p2_01_calibration_manifest.json        # P2-01: Manifest 64 mẫu (token stats, tokenizer hashes, audit 0-overlap)
    ├── p2_03_rkllm_3b_manifest.json           # P2-03: Manifest tổng hợp 3B (W8A8, W8A8_G256, W8A8_G128) + trạng thái board
    ├── p2_03_w4a16_blocker.json               # P2-03: Bằng chứng có cấu trúc về giới hạn phần cứng/SDK đối với W4A16 trên RK3588S
    ├── p2_03_w4a16_guardrail.txt              # P2-03: Log chạy thực tế guardrail từ setup/quantization/convert_rkllm.py
    ├── p2_quantization_results.md             # P2-01 & P2-03: Bảng tổng hợp kết quả sau khi lượng tử hóa (kích thước, SHA256, NPU board)
    └── nhat_runtime_results.md                # Tổng hợp kết quả đo CPU/NPU thực tế trên Orange Pi 5 của Nhật (M1/M2)
```

## Tóm tắt kết quả các Task của Phúc (P2)

- **`P2-01` (Hoàn thành):** Xây dựng tập calibration mở rộng **`64` mẫu** (`32 vi` + `32 en`), phân tầng đều qua **4 nhóm tác vụ** (`reasoning_analysis`, `technical_qa`, `summarization`, `structured_instruction`, `16` mẫu/nhóm) và **16 lĩnh vực**, render bằng `Qwen2Tokenizer` đã khóa (`Qwen/Qwen2.5-3B-Instruct` @ `aa8e72537993ba99e69dfaafa59ed015b17504d1`, verify `6/6` SHA256). Kiểm chứng đạt **`0` trùng lặp** (exact match, 6-gram, 10-gram) trên cả 120 câu hỏi đánh giá tại `datasets/evaluation_dataset.jsonl` và `datasets/evaluation_dataset_en.jsonl`.
  - File: `p2/datasets/calibration_p2_v1.json` (`48,497` bytes, SHA256 `0739fbdbb57f9b61f383abc8f5bb919a7b919aad0ce280a2d6245f4c2b5db9df`).
- **`P2-03` (Hoàn thành kèm bằng chứng blocker `W4A16`):**
  - **Blocker `W4A16`:** Xác minh trực tiếp `convert_rkllm.py --platform rk3588 --dtype w4a16` trả về `exit_code=3` theo giới hạn RKLLM SDK `v1.3.1` (trang 19: `rk3588` chỉ hỗ trợ `w8a8`, `w8a8_g128`, `w8a8_g256`, `w8a8_g512`).
  - **Hai biến thể `3B` chạy thành công trên Orange Pi 5:**
    - `w8a8`: `3,749,534,180` bytes (`3.4920 GiB`), SHA256 `38fda31f5fa384dfc7abd4ba22b0711473b282693a8ab652e10c7bb4a03cb057` (`1.6987 s` TTFT, `6.9691 tok/s`, `3.1026 GiB` RSS).
    - `w8a8_g256`: `3,922,047,132` bytes (`3.6527 GiB`), SHA256 `a50ef33529e21aa96a2ab1d0d575d4fe70a1753467024170c19a5e00074caf7e` (`3.2437 s` TTFT, `4.4826 tok/s`, `3.3351 GiB` RSS).
    - `w8a8_g128`: `4,097,558,620` bytes (`3.8161 GiB`), SHA256 `dfb936b04bfd15c8ddcdb8beb7b18da4d324f6dafaac4cebb4b1cf75753d5320` — convert xong trên host nhưng lỗi `rkllm_init` (`IOVA -12` / `dma map fail`) trên bo mạch.
