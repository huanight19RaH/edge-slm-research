# Kịch bản báo cáo số đo trên board

## Slide 1 — SLM ngoại tuyến: kết quả trên Orange Pi 5

Giới thiệu đây là dữ liệu 3B mới trên thiết bị, tiếp nối báo cáo setup V0. Phân biệt phần đã đo với giới hạn chưa thể nghiệm thu.

Nguồn: Nguồn: đề cương NCKH; phép đo trực tiếp trên board và manifest đã xác minh; thời lượng 35 giây.

## Slide 2 — CPU: Q4 giảm RAM, Q8 giảm TTFT

Chỉ vào cột TTFT rồi Peak RSS. Chọn cấu hình theo ưu tiên thực tế: RAM, độ trễ đầu tiên và tốc độ decode không có cùng thứ hạng.

Nguồn: Nguồn: results/board_baseline_20261209/cpu_summary.json; raw events và telemetry kèm theo; thời lượng 50 giây.

## Slide 3 — Nguồn model và runtime đã được khóa

Theo chuỗi nguồn đến phép đo. Hai GGUF cũ trên board khác manifest nên không dùng làm baseline mới. Artifact tạo lại có receipt riêng, không nhận là byte-identical với file Phúc.

Nguồn: Nguồn: hf_verified.json; gguf_rebuilt_manifest.json; configuration.json từng cấu hình; thời lượng 50 giây.

## Slide 4 — Dung lượng nhỏ hơn không đồng nghĩa nhanh hơn

Chỉ vào Q4 nhỏ hơn Q8 nhưng TTFT ở bảng trước lại dài hơn. Chưa cô lập được nguyên nhân kernel; đây là quan sát của phiên đo, không kết luận tổng quát về mọi quantization.

Nguồn: Nguồn: gguf_rebuilt_manifest.json; cpu_summary.json; thời lượng 50 giây.

## Slide 5 — TTFT được đo từ sự kiện token đầu

Giải thích không lấy prefill_ms thay cho TTFT. Trong phép đo này hai giá trị gần nhau vì model resident, nhưng hai đại lượng vẫn có phạm vi đo khác nhau.

Nguồn: Nguồn: results/board_baseline_20261209/cpu_summary.json; raw events và telemetry kèm theo; thời lượng 50 giây.

## Slide 6 — Q4 decode nhanh hơn một chút trong phiên đo

Độ khác biệt chỉ áp dụng cấu hình và prompt này. Token throughput từ timing native được giữ cùng raw token events; không gọi đây là điểm chất lượng ngôn ngữ.

Nguồn: Nguồn: results/board_baseline_20261209/cpu_summary.json; raw events và telemetry kèm theo; thời lượng 50 giây.

## Slide 7 — Tách dung lượng tệp, RSS và RAM hệ thống

RSS gồm cả các trang file đang resident; MemTotal trừ MemAvailable là heuristic bộ nhớ hệ thống, có tính reclaimability của page cache. Không cộng RSS vào system used.

Nguồn: Nguồn: results/board_baseline_20261209/cpu_summary.json; raw events và telemetry kèm theo; thời lượng 50 giây.

## Slide 8 — Tản nhiệt đã thay đổi cấu hình thí nghiệm

Không gọi 80 độ là giới hạn tuyệt đối của chip. Kernel có passive trips 75 và 85 độ, critical 115 độ. Phiên đã đạt vẫn có thể chạm passive trip; chưa đo tần số để xác lập mức throttling.

Nguồn: Nguồn: cpu_baseline_v1/v2; telemetry v3; thermal trips đọc trực tiếp từ kernel; thời lượng 50 giây.

## Slide 9 — Overhead cần đo lại theo đúng runtime

Nhấn mạnh snapshot này chỉ phân loại anonymous/file-backed. Chưa quy toàn bộ anonymous cho repack hoặc workspace. Cần thí nghiệm riêng trước khi kết luận nguyên nhân.

Nguồn: Nguồn: resident_memory_probe.json, smaps_rollup; snapshot, không phải Peak; thời lượng 50 giây.

## Slide 10 — NPU dùng cùng nguồn model và calibration

Nêu pin source, calibration và runtime hash. Chỉ công nhận thực thi khi callback, token count, device evidence và raw log hợp lệ. Nếu thiếu summary hoàn tất thì trang này chỉ báo trạng thái chuẩn bị.

Nguồn: Nguồn: results/npu_pinned_20261209; calibration_pilot_manifest.json; thời lượng 50 giây.

## Slide 11 — Đối chiếu CPU và NPU trên cùng token IDs

TTFT CPU có transport loopback, NPU tính từ lời gọi RKLLM tới callback. CPU T2/TB1, NPU 3 cores với helper CPU [4,5,6,7]. Thông lượng ở bảng dùng 127 intertoken intervals cho 128 token. Không quy toàn bộ chênh lệch cho NPU.

Nguồn: Nguồn: cpu_summary.json; npu_summary.json; raw token/callback events; thời lượng 50 giây.

## Slide 12 — W4A16 vẫn là blocker của milestone 2

W8A8_G128/G256/G512 được SDK liệt kê cho RK3588 nhưng không phải W4A16. Đề xuất chỉnh phạm vi cần được duyệt; không tự công nhận đủ hai artifact theo đề cương cũ.

Nguồn: Nguồn: Rockchip RKLLM SDK EN 1.3.1, trang 19–20; thời lượng 50 giây.

## Slide 13 — Thí nghiệm tiếp theo cần tách từng yếu tố

Nêu đây là kế hoạch, chưa phải kết luận. Tách kiểm soát tản nhiệt và số luồng, kiểm tra no-repack, rồi đánh giá 60 câu độc lập và độ nhạy calibration.

Nguồn: Nguồn: thiết kế đề xuất dựa trên kết quả phiên đo; chưa có kết quả các phép thử này; thời lượng 50 giây.

## Slide 14 — Bàn giao bằng raw logs và tiêu chí rõ ràng

Kết thúc bằng phần đã có: source pin, CPU measurements, calibration và trạng thái NPU. Không gọi toàn bộ đề cương hoàn tất khi W4A16 và đánh giá chất lượng còn thiếu.

Nguồn: Nguồn: bảng task và báo cáo phương pháp đi kèm; Git branches pipeline và báo cáo; thời lượng 45 giây.
