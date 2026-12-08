# Ma trận Phiên bản & Tương thích NPU RKLLM (Orange Pi 5)
**Dự án:** NCKH SLM Offline – Team B (Phúc – Nhật – Hưng)
**Deliverable Task P0-11:** `NPU smoke log + version matrix`

## 1. Bảng Khóa Phiên bản Hệ thống (Version Lock Matrix)

| Thành phần | Phiên bản khóa | Ghi chú & Trạng thái |
| :--- | :--- | :--- |
| **Phần cứng mục tiêu** | Orange Pi 5 (RK3588S) | 8 Cores CPU + 3 Cores NPU (6.0 TOPS) |
| **Hệ điều hành / Kernel** | Ubuntu 26.04 ARM64 / `6.1.115-vendor-rk35xx` | Nhân Linux Rockchip vendor hỗ trợ NPU |
| **RKNPU Driver** | `v0.9.8` | DRM minor 1 (`/dev/dri/renderD129`) |
| **RKLLM Runtime** | `v1.3.1` | `librkllmrt.so` (C/C++ runtime trên bo mạch) |
| **RKLLM Toolkit** | `v1.3.1` | Dùng trên máy Host x86_64 để convert model |
| **Lượng tử hóa RKLLM 1.3.1 trên RK3588** | `W8A8`, `W8A8_G128/G256/G512` | Theo SDK tr.19; W4A16 không được hỗ trợ. Chỉ W8A8 có smoke log hiện tại |
| **Môi trường Python** | Python 3.11 (`teamb_slm`) | Conda môi trường độc lập trên bo mạch |

## 2. Kết quả Smoke Test trên NPU

- **Mô hình kiểm chứng:** `qwen3-0.6b_w8a8_rk3588.rkllm` (W8A8 quantized)
- **Trạng thái khởi tạo NPU:** `rkllm init success` (Khởi tạo thành công trên phần cứng NPU)
- **Thời gian chạy:** 4.28 s
- **Bằng chứng log chi tiết:** `results/p0_setup/npu_smoke.log`

## Hiệu chỉnh ngày 2026-12-09

Đã đọc lại [SDK tiếng Anh release-v1.3.1](https://github.com/airockchip/rknn-llm/blob/release-v1.3.1/doc/Rockchip_RKLLM_SDK_EN_1.3.1.pdf), tr.19–20. Hỗ trợ dtype trong tài liệu không chứng minh từng artifact chạy được trên board. Hồ sơ JSON P0 được giữ nguyên như bằng chứng lịch sử; trường `supported_dtypes_rk3588` cũ trong đó ghi sai W4A16 và không được dùng làm cấu hình chạy mới. Snapshot trực tiếp ngày 09/12 ở `results/m1_m2_20261209/board_snapshot.json`; chưa xác minh lại hash thư viện runtime đang nạp.
