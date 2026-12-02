# Integration Review & Setup Gate (`P0-15`)

- **Mã Task:** `P0-15`
- **Phụ trách:** Hưng (Benchmark & Evaluation Lead)
- **Ngày đánh giá:** 2026-12-02
- **Nhánh đối chiếu:** `origin/Phuc` (`23454c4`), `origin/feat/tv2-orangepi-setup` (`346af2b`), `feat/hung-p0-setup`
- **Kết luận Setup Gate:** **GO WITH CONDITIONS** (Đạt điều kiện chuyển sang Milestone 1 sau khi xử lý 4 điểm đồng bộ kỹ thuật bên dưới).

---

## 1. Bảng Tổng hợp Trạng thái Toàn đội Phase 0 (`P0-01` – `P0-15`)

### 1.1. Phúc — Model & Quantization (`setup/`)
| Mã Task | Trạng thái trên Git | Bằng chứng kiểm chứng trong repo |
| :--- | :--- | :--- |
| `P0-01` | Hoàn thành | `setup/docs/p0_01_compatibility_matrix.md` — Chốt `Qwen/Qwen2.5-3B-Instruct` làm model chính (`36 KiB/token` KV cache vs `112 KiB/token` của Llama-3.2-3B). |
| `P0-04` | Hoàn thành | `setup/quantization/environment.yml`, `verify_hf_tokenizer.py`, `setup/results/p0_04_tokenizer_check.json` (roundtrip tiếng Việt `true`). |
| `P0-07` | Hoàn thành | `setup/quantization/convert_gguf.py`, `run_gguf_smoke.py`, `setup/results/p0_07_gguf_smoke_log.json` (`llama.cpp` pinned `b12776`). |
| `P0-10` | Hoàn thành (trên Git) | Commit `78e4fe0` + `23454c4` hoàn tất smoke test `rkllm-toolkit v1.3.1` trên Linux x86_64 (`Qwen2.5-0.5B-Instruct_w8a8_opt0_rk3588.rkllm` 755.4 MiB, log `smoke_convert.txt`, guardrail chặn `w4a16`). *(Lưu ý: bảng theo dõi ngoài đang ghi "Đang làm", cần cập nhật thành "Hoàn thành").* |
| `P0-13` | Hoàn thành | `setup/quantization/model_manifest.json` (SHA256 đầy đủ cả 2 file safetensors 3B) và `setup/docs/p0_13_reproducibility_guide.md`. |

### 1.2. Nhật — Edge AI & Runtime (`runtime/`, `benchmarks/`, `docs/`, `results/p0_setup/`)
| Mã Task | Trạng thái trên Git | Bằng chứng kiểm chứng trong repo |
| :--- | :--- | :--- |
| `P0-02` | Hoàn thành | `benchmarks/collect_system_info.py`, `results/p0_setup/system_info.json`, `docs/ssh_access_guide.md`. |
| `P0-05` | Hoàn thành | `docs/device_setup.md`, `results/p0_setup/idle_baseline.log` (Ubuntu 26.04 ARM64, kernel `6.1.115-vendor-rk35xx`, RAM `7.744 GiB`). |
| `P0-08` | Hoàn thành | `benchmarks/run_cpu_smoke.py`, `results/p0_setup/cpu_smoke.log`, `runtime_manifest.json` (`llama.cpp e0b9fd7`, `Qwen2.5-0.5B Q4_K_M`: `90.9 t/s` prompt, `41.8 t/s` gen, Peak RSS `740.39 MiB`). |
| `P0-11` | Hoàn thành | `benchmarks/run_npu_smoke.py`, `results/p0_setup/npu_smoke.log`, `version_matrix.json`, `docs/version_matrix.md` (`RKNPU v0.9.8`, `rkllm-runtime v1.3.1`: `rkllm init success`, Prefill `506.71 t/s`, Gen `26.46 t/s`, Peak `816.64 MB`). |
| `P0-14` | Hoàn thành | `runtime/setup_runtime.sh` tự động kiểm tra `/dev/dri/renderD129`, ZRAM, build `llama.cpp`/`llm_demo` và chạy smoke test tuần tự. |

### 1.3. Hưng — Benchmark & Evaluation (`configs/`, `datasets/`, `benchmarks/`, `docs/`, `tests/`)
| Mã Task | Trạng thái trên Git | Bằng chứng kiểm chứng trong repo |
| :--- | :--- | :--- |
| `P0-03` | Hoàn thành | Commit `114e61d` trên `main`: cấu trúc thư mục gốc, `README.md`, `.gitignore`, `requirements.txt`, `configs/`. |
| `P0-06` | Hoàn thành | `docs/benchmark_protocol.md` và `configs/result_schema.json`. |
| `P0-09` | Hoàn thành | `datasets/evaluation_dataset.jsonl` (60 câu hỏi tổng quát phân tầng 4 nhóm x 15 câu từ HF benchmarks), `datasets/dataset_manifest.json` và `docs/evaluation_rubric.md`. |
| `P0-12` | Hoàn thành | `benchmarks/benchmark_runner.py`, `results/p0_setup/sample_benchmark_results.json`, `tests/test_p0_benchmark_and_dataset.py`. |
| `P0-15` | Hoàn thành | Tài liệu review này (`docs/setup_review.md`). |

---

## 2. Các Điểm Sai lệch Tích hợp Cần Đồng bộ trước Milestone 1

Qua đối chiếu chéo toàn bộ mã nguồn giữa nhánh của Phúc (`origin/Phuc`) và Nhật (`origin/feat/tv2-orangepi-setup`), phát hiện **04 điểm không nhất quán kỹ thuật** cần thống nhất ngay đầu Tuần 2:

1. **Mâu thuẫn về hỗ trợ `W4A16` trên RK3588S (Mức độ: Cao):**
   - Bằng chứng từ `P0-10` của Phúc (`setup/docs/p0_10_rkllm_support_matrix.md`, SDK v1.3.1 tr. 19) khẳng định **`rk3588` KHÔNG hỗ trợ `w4a16`**, chỉ hỗ trợ `w8a8` và `w8a8_g128/256/512`.
   - Tuy nhiên, `docs/version_matrix.md` và `results/p0_setup/version_matrix.json` của Nhật vẫn liệt kê `"supported_dtypes_rk3588": ["W8A8", "W4A16", "FP16"]`, và `configs/models.yaml` ban đầu cũng đang ghi `["W8A8", "W4A16"]`.
   - **Hành động:** Cập nhật `version_matrix` và `configs/models.yaml` sang `["W8A8", "W8A8_G128"]` cho NPU RK3588S, ghi rõ `W4A16` là giới hạn SDK/phần cứng của RK3588S.

2. **Chưa thống nhất đường dẫn thư mục `setup/` và thư mục gốc (Mức độ: Trung bình):**
   - Toàn bộ script/doc/log của Phúc nằm dưới `setup/quantization/`, `setup/docs/`, `setup/results/`, trong khi của Nhật và Hưng nằm trực tiếp ở `docs/`, `benchmarks/`, `results/`, `configs/`.
   - **Hành động:** Giữ nguyên `setup/` làm hồ sơ Phase 0 để tránh phá hỏng liên kết báo cáo, nhưng từ Milestone 1 trở đi (`P1-01`+) mọi script mới của Phúc cần đặt tại `quantization/` ở root theo đúng `README.md`.

3. **Artifact Smoke Test NPU chưa khớp giữa Host và Board (Mức độ: Trung bình):**
   - Phúc xuất `Qwen2.5-0.5B-Instruct_w8a8_opt0_rk3588.rkllm` ở `P0-10`, còn script `benchmarks/run_npu_smoke.py` của Nhật đang trỏ tới `qwen3-0.6b_w8a8_rk3588.rkllm`.
   - **Hành động:** Dùng `benchmarks/benchmark_runner.py` (có tham số `--model` linh hoạt thay vì hardcode đường dẫn) và kiểm chứng lại một lượt bằng chính artifact `Qwen2.5` trước khi chạy bản `3B`.

4. **Thuật toán nén ZRAM thực tế vs Cấu hình lý thuyết (Mức độ: Thấp):**
   - Thực tế `results/p0_setup/system_info.json` cho thấy Orange Pi 5 đang dùng `/dev/zram0` `3.9G lzo-rle` + `/dev/zram1` `200M zstd`, trong khi `configs/hardware_orangepi5.yaml` ban đầu ghi `lz4`.
   - **Hành động:** Nhật chuẩn hóa lại cấu hình ZRAM trong `P1-02` và cập nhật `configs/hardware_orangepi5.yaml` khớp với thiết lập được chọn trên bo mạch.

---

## 3. Quyết định Cổng Chuyển pha (Setup Gate Decision)

- **Phê duyệt chuyển sang Milestone 1 (`GO WITH CONDITIONS`):**
  1. Cả hai toolchain cốt lõi (`llama.cpp` ARM64 và `rkllm-toolkit` / `rkllm-runtime v1.3.1`) đều đã chạy smoke test thành công (`exit_code = 0`).
  2. Model chính `Qwen/Qwen2.5-3B-Instruct` đã được khóa SHA256 và tương thích KV Cache cho ngưỡng `6.5 GiB`.
  3. Toàn bộ giao thức đo (`P0-06`), bộ 60 câu hỏi (`P0-09`) và `benchmark_runner.py` (`P0-12`) đã sẵn sàng tiếp nhận artifact `Q8_0` và `Q4_K_M` từ Phúc (`P1-01`) và cấu hình OS/ZRAM chuẩn hóa từ Nhật (`P1-02`).
