# Phạm vi M2 đã được điều chỉnh — 09/12/2026

> Kết quả cuối: W8A8 và W8A8_G256 đều đã đủ 1 warm-up + 5 lượt trên NPU, đúng counts/hash/device/guard. Xem [nghiệm thu kỹ thuật](m1_m2_technical_acceptance_20261209.md). Những câu mô tả G256 còn là ứng viên bên dưới là lịch sử trước khi kiểm chứng hoàn tất.

Người dùng xác nhận trong chat: “W4A16 không còn quan tâm nữa. Cái này giới hạn trên driver rồi, không chỉnh sửa được nữa, đổi sang định dạng khác dùng là được”. Quyết định này thay yêu cầu W4A16 của đề cương gốc; không cần xin lại phê duyệt thay định dạng.

M2 hiện hướng tới W8A8 thường và một biến thể RKLLM được SDK hỗ trợ, thực sự chạy được trên Orange Pi 5. Không chỉnh sửa driver. W4A16 bị loại khỏi tiêu chí còn thiếu; không được gọi grouped W8A8 là 4-bit hoặc suy kết quả weight-only 4-bit từ thí nghiệm này. Đề cương/worksheet Google gốc chưa được sửa trong lượt này.

## Bằng chứng và bước tiếp

- W8A8 thường: đủ 1 warm-up + 5 lượt, cùng 256 input IDs / 128 output IDs, nguồn/hash đã kiểm chứng.
- W8A8_G128: conversion exit 0, artifact hash khớp khi deploy. Khởi tạo board exit 3, 0 lượt đo; kernel ghi `failed to allocate IOVA: -12` và `dma map 3085697024 fail`. Không có TTFT/tốc độ G128 hợp lệ. Lỗi IOVA không tự chứng minh hết RAM hệ thống; không kết luận nguyên nhân sâu hơn khi chưa cô lập.
- Thử W8A8_G256 được SDK 1.3.1 hỗ trợ, giữ cùng source revision, calibration, context2048, hybrid_rate0 và protocol. Đây là ứng viên, chưa được công nhận chạy thành công.
- Chỉ chấp nhận biến thể mới khi hash/version/device evidence, token counts, warm-up +5 lượt và resource guard đều hợp lệ. Sau kết quả hợp lệ và báo cáo đã push, kết thúc lịch; nếu các phương án trong phạm vi không giải quyết được blocker, lưu kết luận rồi kết thúc lịch tránh lặp vô hạn.

M1 vẫn còn giới hạn số luồng/nhiệt và memory-budget calibration. Bộ 60 câu chất lượng/context sweep thuộc M3, không gộp vào phần thiếu của M1/M2.
