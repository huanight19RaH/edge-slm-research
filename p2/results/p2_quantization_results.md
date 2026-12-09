# Kết quả Lượng tử hóa Phase 2 (`P2-01` & `P2-03`) — `Qwen/Qwen2.5-3B-Instruct`

- **Model gốc:** `Qwen/Qwen2.5-3B-Instruct` (revision `aa8e72537993ba99e69dfaafa59ed015b17504d1`)
- **Toolchain:** `rkllm-toolkit==1.3.1` (`target_platform="rk3588"`, `num_npu_core=3`, `max_context=2048`, `optimization_level=0`, `algorithm="normal"`)
- **Phụ trách:** Phúc (`P2-01`, `P2-03`)

---

## 1. Kết quả Bộ Calibration (`P2-01`)

- **Tệp dataset:** [`calibration_p2_v1.json`](../datasets/calibration_p2_v1.json) (`64` mẫu, `48,497` bytes)
- **SHA256:** `0739fbdbb57f9b61f383abc8f5bb919a7b919aad0ce280a2d6245f4c2b5db9df`
- **Phân bổ:** `32` tiếng Việt + `32` tiếng Anh; `16` mẫu/nhóm trên `4` nhóm tác vụ; `16` lĩnh vực (`CC0-1.0`)
- **Độ dài token (`Qwen2Tokenizer`):** input `45`–`319` (median `86.0`, tổng `6,590`); target `27`–`123` (median `62.0`, tổng `4,160`)
- **Kiểm tra tách biệt 60 câu đánh giá:** `PASSED_ZERO_NGRAM_OVERLAP` (`overlap_count = 0` trên cả `evaluation_dataset.jsonl` và `evaluation_dataset_en.jsonl`)

---

## 2. Kết quả Lượng tử hóa RKLLM `3B` (`P2-03`)

| Định dạng (`dtype`) | Trạng thái Convert (Host x86_64) | Dung lượng (`bytes` / `GiB` / `GB`) | SHA256 | Thời gian & Peak Host RAM | Trạng thái trên Orange Pi 5 (`RK3588S`) |
| :--- | :---: | :---: | :--- | :---: | :--- |
| **`w8a8`** | `COMPLETED` | `3,749,534,180` (`3.4920 GiB` / `3.7495 GB`) | `38fda31f5fa384dfc7abd4ba22b0711473b282693a8ab652e10c7bb4a03cb057` | `1361.7 s` · `14.514 GiB` RSS (`2.82 GiB` swap) | **Đạt (5 lượt):** TTFT `1.698683 s`, decode `6.9691 tok/s`, Peak RSS `3.1026 GiB`, Peak Sys `4.3888 GiB` |
| **`w8a8_g256`** | `COMPLETED` | `3,922,047,132` (`3.6527 GiB` / `3.9220 GB`) | `a50ef33529e21aa96a2ab1d0d575d4fe70a1753467024170c19a5e00074caf7e` | `1299.7 s` · `14.676 GiB` RSS (`3.351 GiB` swap) | **Đạt (5 lượt):** TTFT `3.243714 s`, decode `4.4826 tok/s`, Peak RSS `3.3351 GiB`, Peak Sys `4.6056 GiB` |
| **`w8a8_g128`** | `COMPLETED` | `4,097,558,620` (`3.8161 GiB` / `4.0976 GB`) | `dfb936b04bfd15c8ddcdb8beb7b18da4d324f6dafaac4cebb4b1cf75753d5320` | `1300.8 s` · `14.679 GiB` RSS (`3.999 GiB` swap) | **Thất bại `rkllm_init` (`exit 3`, 0 lượt):** kernel báo `failed to allocate IOVA: -12`, `dma map 3085697024 fail` |
| **`w4a16`** | `BLOCKED (exit 3)` | `—` | `—` | `—` | **Không hỗ trợ trên RK3588S** (RKLLM SDK v1.3.1 tr. 19 chỉ hỗ trợ `w4a16` trên RK3576 / RV1126B / RK3562) |

---

## 3. Tóm tắt Kết luận Kỹ thuật

1. **Hai cấu hình NPU khả dụng trên Orange Pi 5:** `w8a8` (`3.4920 GiB`) và `w8a8_g256` (`3.6527 GiB`), đều giữ Peak System RAM dưới trần `6.5 GB SI` (`6.0536 GiB`) ở `context=512` (`4.3888 GiB` và `4.6056 GiB`).
2. **Blocker `W4A16` đã có bằng chứng đầy đủ:** Guardrail chặn với `exit_code=3` ([`p2_03_w4a16_guardrail.txt`](./p2_03_w4a16_guardrail.txt), [`p2_03_w4a16_blocker.json`](./p2_03_w4a16_blocker.json)) và được nhóm duyệt thay bằng `w8a8` + `w8a8_g256` ([`docs/m2_scope_decision_20261209.md`](../../docs/m2_scope_decision_20261209.md)).
3. **Toàn bộ tệp kiểm tra toàn vẹn:** [`checksums.sha256`](./checksums.sha256) và [`p2_03_rkllm_3b_manifest.json`](./p2_03_rkllm_3b_manifest.json).
