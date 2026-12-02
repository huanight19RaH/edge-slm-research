# Giao thức Đo lường & Định nghĩa Metrics (Benchmark Protocol)

- **Mã Task:** `P0-06`
- **Phụ trách:** Hưng (Benchmark & Evaluation Lead)
- **Phạm vi áp dụng:** Toàn bộ các mốc thí nghiệm CPU (`llama.cpp`) và NPU (`rkllm-runtime`) trên **Orange Pi 5 (RK3588S, 8GB LPDDR4X RAM)** từ Milestone 1 đến Milestone 4.

---

## 1. Điều kiện Tiền đề trước khi Đo (Pre-run Conditions)

Để đảm bảo tính lặp lại và tránh nhiễu nhiệt/bộ nhớ trên thiết bị biên:

1. **Thực thi tuần tự tuyệt đối:** Không bao giờ chạy đồng thời workload CPU (`llama.cpp`) và workload NPU (`rkllm`) trong cùng thời điểm đo.
2. **Môi trường nền sạch:** Tắt các tiến trình đồ họa không cần thiết; chỉ giữ lại dịch vụ hệ thống tối thiểu (`ssh`, `tailscaled`).
3. **Kiểm tra nhiệt độ nghỉ (Thermal Gate):** Nhiệt độ `soc-thermal` trước mỗi phiên đo phải ổn định dưới `55.0 °C` (nhiệt độ nghỉ chuẩn quan sát ở `P0-05` là `40.5 – 43.5 °C`). Nếu vượt ngưỡng, tạm nghỉ `60–120` giây trước khi chạy cấu hình tiếp theo.
4. **Kiểm tra Memory Budget:**
   - Tổng RAM vật lý khả dụng trên OS: `7.744 GiB` (`8,314,740,736` bytes).
   - **Trần an toàn tuyệt đối (`safe_budget_gib`):** `6.50 GiB`.
   - **Ngưỡng cảnh báo (`oom_warning_gib`):** `6.00 GiB`.
   - Mọi cấu hình có Peak System RAM vượt `6.50 GiB` hoặc bị `SIGKILL` (OOM killer) đều phải gắn cờ `oom_flag = true` và `within_budget_6_5_gib = false`.
5. **Chính sách Warm-up:**
   - Lượt suy luận đầu tiên sau khi nạp model vào RAM/NPU phải được đánh dấu `is_warmup = true` và không tính vào trung bình TTFT/Tokens/s của báo cáo chính thức (nhằm loại bỏ nhiễu page-fault và biên dịch/nạp kernel ban đầu).

---

## 2. Định nghĩa Metrics Chuẩn

### 2.1. Nhóm Latency & Throughput
| Tên trường (`result_schema.json`) | Đơn vị | Định nghĩa & Công thức | Nguồn đo |
| :--- | :---: | :--- | :--- |
| `model_init_ms` | `ms` | Thời gian nạp trọng số mô hình và khởi tạo context | RKLLM (`Model init time (ms)`) hoặc wall-clock trước prompt eval |
| `ttft_ms` | `ms` | **Time To First Token:** Thời gian pha Prefill từ lúc nạp prompt tới khi sinh token đầu tiên (`prefill_time_ms`) | RKLLM `Prefill Total Time (ms)` hoặc `prompt_tokens / prefill_tps * 1000` |
| `prefill_tokens_per_sec` | `tok/s` | Tốc độ xử lý prompt đầu vào (`prompt_tokens / (ttft_ms / 1000)`) | `llama.cpp` `[ Prompt: X t/s ]` / RKLLM `Prefill Tokens per Second` |
| `decode_tokens_per_sec` | `tok/s` | Tốc độ sinh token ở pha Decode (`generated_tokens / (decode_time_ms / 1000)`) | `llama.cpp` `[ Generation: Y t/s ]` / RKLLM `Generate Tokens per Second` |
| `total_elapsed_sec` | `s` | Tổng thời gian wall-clock của một lượt đo (bao gồm init nếu cold-start) | `time.monotonic()` trong `benchmark_runner.py` |

### 2.2. Nhóm Bộ nhớ & Tài nguyên Hệ thống
| Tên trường (`result_schema.json`) | Đơn vị | Định nghĩa & Công thức | Ngưỡng đánh giá |
| :--- | :---: | :--- | :--- |
| `peak_rss_mib` | `MiB` | Đỉnh bộ nhớ RSS của tiến trình inference (`psutil.Process.memory_info().rss` hoặc RKLLM `Peak Memory Usage (MB)`) | Càng thấp càng tốt |
| `sys_ram_used_peak_gib` | `GiB` | Đỉnh RAM hệ thống đang dùng (`total - available`) trong quá trình chạy | Bắt buộc `<= 6.50 GiB` |
| `sys_ram_available_min_gib` | `GiB` | Mức RAM khả dụng thấp nhất ghi nhận được trong quá trình chạy | Càng cao càng tốt (`>= 1.24 GiB`) |
| `zram_used_delta_mib` | `MiB` | Chênh lệch dung lượng ZRAM bị đẩy vào swap (`swap_used_after - swap_used_before`) | Theo dõi mức độ áp lực bộ nhớ |
| `within_budget_6_5_gib` | `bool` | `true` nếu `sys_ram_used_peak_gib <= 6.50` và `exit_code == 0` | Điều kiện đạt chuẩn |
| `oom_flag` | `bool` | `true` nếu tiến trình bị OOM kill (`exit_code in {-9, 137}`) hoặc vượt trần `6.50 GiB` | Phải bằng `false` |

### 2.3. Nhóm Nhiệt độ (Thermal Telemetry)
| Tên trường | Đơn vị | Định nghĩa |
| :--- | :---: | :--- |
| `temp_start_c` | `degC` | Nhiệt độ `soc-thermal` tại `/sys/class/thermal/thermal_zone0/temp` ngay trước khi chạy |
| `temp_peak_c` | `degC` | Đỉnh nhiệt độ ghi nhận trong suốt quá trình polling (`50 ms`) |
| `temp_end_c` | `degC` | Nhiệt độ ngay sau khi tiến trình kết thúc |

---

## 3. Tham số Sinh (Decoding Parameters) Cố định cho Đối chứng

Để đảm bảo công bằng giữa CPU (`llama.cpp`) và NPU (`rkllm`), mọi bài đo benchmark hiệu năng và chất lượng sử dụng chung bộ tham số chuẩn:
- `temperature`: `0.0` (greedy decoding cho đánh giá chất lượng 60 câu hỏi và baseline tái lập; nếu runtime yêu cầu `> 0` dùng `0.1` với seed cố định `42`).
- `top_p`: `1.0` (khi greedy) hoặc `0.9` (khi stress-test hội thoại).
- `repeat_penalty`: `1.1`.
- `max_new_tokens`: `128` (benchmark latency ngắn) hoặc `256` (đánh giá 60 câu hỏi `datasets/evaluation_dataset.jsonl`).
- `threads` (CPU `llama.cpp`): `4` (ghim vào 4 nhân hiệu năng cao Cortex-A76 khi đo chuẩn CPU).
- `npu_cores` (NPU `rkllm`): `3` (tối đa 3 nhân NPU RK3588S, tổng 6.0 TOPS).

---

## 4. Ma trận Lượng tử hóa & Mốc Ngữ cảnh Khảo sát

### 4.1. Lưu ý Quan trọng sau Setup Gate (`P0-10`)
Theo kết quả kiểm chứng `rkllm-toolkit v1.3.1` (tài liệu SDK tr. 19) ở `P0-10`:
- `rk3588` **hỗ trợ:** `w8a8`, `w8a8_g128`, `w8a8_g256`, `w8a8_g512`.
- `rk3588` **KHÔNG hỗ trợ:** `w4a16`, `w4a16_g*`, `w4a8_g32`.
Do đó, ma trận đối chứng trên Orange Pi 5 được chuẩn hóa gồm:
1. **CPU (`llama.cpp`):** `GGUF Q8_0`, `GGUF Q4_K_M`
2. **NPU (`rkllm`):** `RKLLM W8A8`, `RKLLM W8A8_G128` (hoặc cấu hình `hybrid_rate` được thống nhất ở Milestone 2)

### 4.2. Khảo sát KV Cache & Stress-test
- **Mốc Context Length (Milestone 3):** `512`, `1024`, `2048`, `4096` tokens.
- **Stress-test hội thoại (Milestone 4):** `15` lượt hội thoại liên tục tích lũy lịch sử chat, đo độ trễ và Peak RAM tại mỗi lượt `turn = 1..15`.

---

## 5. Quy ước Lưu trữ Kết quả
- Toàn bộ kết quả đo chuẩn hóa phải tuân thủ schema tại [configs/result_schema.json](../configs/result_schema.json).
- File CSV/JSON tổng hợp lưu trong `results/<milestone>/` kèm `git_commit` và cờ `is_dry_run` (`false` cho số liệu thật trên Orange Pi 5).
