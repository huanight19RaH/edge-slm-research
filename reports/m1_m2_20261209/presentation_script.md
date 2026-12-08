# Kịch bản báo cáo M1–M2

Quan hệ: nhóm nghiên cứu báo cáo kỹ thuật với giảng viên hướng dẫn.

## Slide 1 — SLM ngoại tuyến trên Orange Pi 5

Mở đầu với câu hỏi: đã có bằng chứng nào để đi từ setup sang benchmark 3B? Đây là báo cáo tiến độ, chưa phải nghiệm thu M1 hoặc M2.

Thời lượng: 35 giây. Nguồn: Nguồn: đề cương NCKH; worksheet; repo edge-slm-research

## Slide 2 — M1 có artifact; số đo 3B còn thiếu

Chỉ vào cột bằng chứng trước, rồi cột còn thiếu. Không suy diễn từ smoke 0.5B/0.6B thành hiệu năng 3B.

Thời lượng: 60 giây. Nguồn: Nguồn: p1/results/; docs/setup_review.md; snapshot board ngày 09/12

## Slide 3 — Cùng model gốc, hai đường thực thi

Theo đường trái sang phải. Hai nhánh cùng nguồn model nhưng khác cả runtime và định dạng lượng tử hóa; so sánh không cô lập riêng lợi ích NPU.

Thời lượng: 60 giây. Nguồn: Nguồn: setup/quantization/model_manifest.json; configs/models.yaml

## Slide 4 — Q4_K_M giảm 41,26% dung lượng tệp

Chỉ vào hai cột Q8 và Q4. Kích thước này do manifest ghi nhận; chưa tự hash lại tệp trọng số tại board. F16 là trung gian tham chiếu.

Thời lượng: 60 giây. Nguồn: Nguồn: p1/results/p1_01_gguf_3b_manifest.json — máy Phúc, 02/12/2026

## Slide 5 — GQA giữ KV FP16 ở 144 MiB tại 4096

Đọc trục token và MiB. Đây là mô hình lý thuyết cache FP16 một chuỗi; runtime có thể cấp phát toàn context, alignment hoặc cache dtype khác.

Thời lượng: 60 giây. Nguồn: Nguồn: setup/quantization/model_manifest.json; công thức KV FP16

## Slide 6 — Ngân sách dự toán chưa bảo đảm tránh OOM

Chỉ phần trọng số, cache rồi overhead. Mô hình tính cho môi trường nhàn rỗi giả định; board đang bận không có cùng overhead. 6.5 GB SI khác 6.5 GiB.

Thời lượng: 60 giây. Nguồn: Nguồn: p1/results/p1_03_memory_budget.json; assumptions P1-03

## Slide 7 — Board đang có workload cạnh tranh RAM

Chỉ vùng đang dùng và khả dụng. Một Python khoảng 3.25 GiB RSS cùng desktop đang hoạt động. Không dừng workload của nhóm để lấy số đẹp; cần phiên đo được bố trí riêng.

Thời lượng: 60 giây. Nguồn: Nguồn: results/m1_m2_20261209/board_snapshot.json; thời điểm UTC lưu trong JSON

## Slide 8 — W4A16 bị chặn trên RK3588 ở SDK 1.3.1

SDK đã được đọc trực tiếp. W8A8_G128 là ứng viên cùng 8-bit grouped; không gọi nó là W4A16 hoặc tự xem là phương án thay thế đã được duyệt.

Thời lượng: 60 giây. Nguồn: Nguồn: Rockchip RKLLM SDK EN 1.3.1, tr.19–20; xem URL đầy đủ trong notes

## Slide 9 — Calibration pilot đã tách khỏi evaluation

Giới thiệu đây là pilot ngắn, không phải tập tối ưu. Kiểm tra trùng 10 từ liên tiếp không chứng minh hết rò rỉ ngữ nghĩa. Chưa chạy chuyển đổi với tập này.

Thời lượng: 60 giây. Nguồn: Nguồn: datasets/calibration_pilot_manifest.json; build_calibration_pilot.py

## Slide 10 — TTFT cần đo tới token đầu tiên

Theo trục thời gian. Prefill là một phần đường đi; TTFT còn chứa phần xử lý request và token đầu. Chiều dài thanh chỉ mô tả thứ tự, không phải tỷ lệ số đo.

Thời lượng: 60 giây. Nguồn: Nguồn: benchmarks/benchmark_runner.py; tests/test_measurement_integrity.py

## Slide 11 — Ba phép thử có thể làm rõ trade-off

Nêu biến thay đổi và biến giữ cố định. Chỉ bắt đầu sau khi baseline hợp lệ; ưu tiên phép thử có thể bác bỏ giả thuyết thay vì chỉ tìm một tốc độ cao.

Thời lượng: 60 giây. Nguồn: Nguồn: thiết kế đề xuất trong docs/m1_m2_progress_20261209.md

## Slide 12 — Đóng M1 trước, rồi kiểm chứng NPU 3B

Kết thúc bằng điều kiện rõ ràng để đóng milestone. Phúc bàn giao artifact, Nhật kiểm tra board, Hưng đo và tổng hợp; W4A16 vẫn là blocker đến khi phạm vi được duyệt.

Thời lượng: 50 giây. Nguồn: Nguồn: task P1-02…P2-06 trong worksheet; kế hoạch triển khai đề xuất
