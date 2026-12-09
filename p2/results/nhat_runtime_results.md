# Tổng hợp Kết quả Thực nghiệm trên Orange Pi 5 (Nhật — Edge AI & Runtime)

> Tài liệu này tổng hợp các số liệu phần cứng, cấu hình hệ thống và kết quả đo thực tế trên bo mạch **Orange Pi 5 (RK3588S, 8GB RAM)** do **Nhật (`qnhat`)** thực hiện và ghi nhận trên nhánh `main` tính đến ngày `09/12/2026`.

---

## 1. Cấu hình Phần cứng, Hệ điều hành & Driver (`P0-02`, `P1-02`, `P2-02`)

| Hạng mục | Thông số xác minh trên bo mạch | Nguồn chứng cứ |
| :--- | :--- | :--- |
| **Bo mạch / SoC** | Orange Pi 5 — Rockchip `RK3588S` (`aarch64`) | [`results/p0_setup/system_info.json`](../../results/p0_setup/system_info.json) |
| **CPU** | 8 nhân big.LITTLE: `4x Cortex-A76` (max `2256 MHz`) + `4x Cortex-A55` (max `1800 MHz`), governor `ondemand` | [`results/p0_setup/system_info.json`](../../results/p0_setup/system_info.json) |
| **Hệ điều hành / Kernel** | Ubuntu `26.04` (ARM64), kernel `6.1.115-vendor-rk35xx` | [`results/m1_m2_20261209/board_snapshot.json`](../../results/m1_m2_20261209/board_snapshot.json) |
| **RAM vật lý khả dụng** | `8,314,740,736` bytes (`7.7437 GiB`) | [`results/m1_completion_20261209/empirical_memory_model.json`](../../results/m1_completion_20261209/empirical_memory_model.json) |
| **Ngưỡng ngân sách an toàn** | `6,500,000,000` bytes (`6.0536 GiB`) | [`results/m1_completion_20261209/milestone_acceptance.json`](../../results/m1_completion_20261209/milestone_acceptance.json) |
| **ZRAM** | `/dev/zram0` `lzo-rle`, `4,157,370,368` bytes (`~3.872 GiB`, priority `5`) + `/dev/zram1` `zstd` `200 MiB` | [`results/m1_m2_20261209/board_snapshot.json`](../../results/m1_m2_20261209/board_snapshot.json) |
| **Lưu trữ** | NVMe SSD PCIe 3.0 (`/dev/nvme0n1p1`, `464.64 GiB`) | [`results/p0_setup/system_info.json`](../../results/p0_setup/system_info.json) |
| **NPU & Driver** | Rockchip NPU 3 nhân (`6.0 TOPS INT8`), driver `rknpu v0.9.8`, runtime `librkllmrt.so v1.3.1`; `/dev/dri/card1` và `/dev/dri/renderD129` cùng trỏ về `fdab0000.npu` | [`results/npu_pinned_20261209/npu_summary.json`](../../results/npu_pinned_20261209/npu_summary.json) |
| **CPU Runtime (`llama.cpp`)** | `version: 1.1.0-dev (build 1, commit e38ea71)`, biên dịch `GNU 15.2.0` (`aarch64`, NEON `+dotprod`) | [`results/m1_completion_20261209/cpu_summary.json`](../../results/m1_completion_20261209/cpu_summary.json) |

---

## 2. Kết quả Benchmark CPU Baseline (`P1-04`, `P1-05` — Milestone 1)

- **Model & Giao thức:** `Qwen/Qwen2.5-3B-Instruct` (`aa8e72537993ba99e69dfaafa59ed015b17504d1`), `context=512`, `input=256` tokens, `output=128` tokens (`temperature=0`, `seed=42`, `ignore_eos=true`), `1` lượt làm nóng + `5` lượt đo/cấu hình.
- **Kiểm soát CPU & Nhiệt:** `T8/TB8` ghim cứng trên cả 8 nhân `0–7`, giới hạn xung trần tạm thời `1,200 MHz` (`408–1200 MHz`), `poll=0`, cổng chờ làm nguội dưới `55°C` trước mỗi lượt, và đã khôi phục xung gốc sau khi đo.

| Cấu hình CPU | Số lượt | TTFT median (`s`) | Prefill (`tok/s`) | Intertoken decode (`tok/s`) | Peak RSS (`GiB`) | Peak System RAM (`GiB`) | Nhiệt đỉnh (`°C`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`CPU Q4_K_M`** | `5` | `16.5282` | `15.4935` | `4.5858` | `3.6801` | `3.1782` | `63.769` |
| **`CPU Q8_0`** | `5` | `10.1776` | `25.1627` | `3.8384` | `5.1555` | `4.3658` | `66.538` |

- **Hiệu chỉnh mô hình bộ nhớ thực nghiệm (`P1-06`):**
  - RAM hệ thống trước khi nạp model (`system_before_load`): `1.2763 GiB`.
  - Sai số/phần dư hệ thống hiệu chuẩn tại `ctx=512` (`empirical_system_residual`): `0.0869 GiB`.
  - Tại `ctx=512`, `CPU Q4_K_M` (`3.1782 GiB`) và `CPU Q8_0` (`4.3658 GiB`) đều nằm dưới trần `6.0536 GiB` (`6.5 GB SI`).

---

## 3. Kết quả Triển khai & Benchmark NPU RKLLM (`P2-02`, `P2-04`, `P2-05` — Milestone 2)

- **Model & Giao thức:** `Qwen/Qwen2.5-3B-Instruct` (`aa8e725`, convert từ `calibration_pilot_v1.json`), `context=512`, `input=256` tokens, `output=128` tokens, `3 NPU cores`, helper CPU `4–7`, `1` warm-up + `5` lượt đo.

| Cấu hình NPU | Trạng thái trên Orange Pi 5 | TTFT median (`s`) | Prefill (`tok/s`) | Intertoken decode (`tok/s`) | Peak RSS (`GiB`) | Peak System RAM (`GiB`) | Nhiệt đỉnh (`°C`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`NPU W8A8`** | **Đạt (`5` lượt)** | `1.6987` | `150.7649` | `6.9691` | `3.1026` | `4.3888` | `66.538` |
| **`NPU W8A8_G256`** | **Đạt (`5` lượt)** | `3.2437` | `78.9384` | `4.4826` | `3.3351` | `4.6056` | `64.692` |
| **`NPU W8A8_G128`** | **Lỗi `rkllm_init` (`exit 3`, `0` lượt)** | `—` | `—` | `—` | `—` | `—` | `—` |

- **Chi tiết lỗi `NPU W8A8_G128` ([`kernel_allocation.txt`](../../results/experiment_w8a8_g128_20261209/board_init_failed/kernel_allocation.txt)):**
  ```text
  [264459.982370] RKNPU: failed to allocate IOVA: -12
  [264459.983761] RKNPU fdab0000.npu: RKNPU: rknpu_gem_get_pages: dma map 3085697024 fail
  ```

---

## 4. So sánh Tổng hợp 4 Cấu hình Đạt Nghiệm thu M1/M2 & Giới hạn

Nguồn đối chiếu chính thức: [`results/m1_completion_20261209/comparison_four_configs.csv`](../../results/m1_completion_20261209/comparison_four_configs.csv) và [`docs/m1_m2_technical_acceptance_20261209.md`](../../docs/m1_m2_technical_acceptance_20261209.md).

1. **Tốc độ phản hồi đầu (TTFT):** `NPU W8A8` (`1.6987 s`) nhanh hơn **`9.73×`** so với `CPU Q4_K_M` (`16.5282 s`) và **`5.99×`** so với `CPU Q8_0` (`10.1776 s`).
2. **Tốc độ sinh token (Intertoken decode):** `NPU W8A8` (`6.9691 tok/s`) nhanh hơn **`1.52×`** so với `CPU Q4_K_M` (`4.5858 tok/s`) và **`1.82×`** so với `CPU Q8_0` (`3.8384 tok/s`).
3. **Ngân sách RAM (`ctx=512`):** Cả 4 cấu hình (`3.1782–4.6056 GiB` Peak System RAM) đều nằm dưới trần `6.0536 GiB` (`6.5 GB SI`).
4. **Giới hạn cần lưu ý khi trích dẫn:**
   - CPU chạy giới hạn xung trần `1.2 GHz` để giữ nhiệt dưới `80°C` và đo TTFT qua HTTP loopback (`llama-server`), trong khi NPU chạy chính sách xung mặc định và đo TTFT từ lời gọi `rkllm_run` tới token callback đầu tiên.
   - Khi so `CPU Q4_K_M` với `NPU W8A8`, cả backend phần cứng lẫn phương pháp lượng tử hóa cùng thay đổi, nên không quy toàn bộ chênh lệch cho riêng NPU.
   - Các thí nghiệm `ctx=1024/2048/4096`, đánh giá chất lượng 60 câu (`M3`) và stress-test 15 lượt hội thoại (`M4`) thuộc các pha tiếp theo, chưa nằm trong bảng nghiệm thu `ctx=512` này.
