# Tiếp tục khi quota / tài nguyên sẵn sàng

> Cập nhật phạm vi 09/12: người dùng đã bỏ W4A16, cho phép định dạng khác và giữ nguyên driver. Xem [quyết định hiện hành](m2_scope_decision_20261209.md). Các nhận định W4A16 còn là blocker bên dưới là lịch sử trước quyết định; G128 hiện init lỗi IOVA, G256 là ứng viên tiếp theo.

## Lịch đã tạo trên host

Automation heartbeat `b44da5c5-551a-4ce6-b7f9-6e62ffce54ca`, ACTIVE, mỗi giờ trong chat hiện tại. Đã xác minh bằng automation view và file cấu hình local. Đây là lịch thử lại, không phải sự kiện phát hiện chính xác lúc quota hồi; lượt chạy còn phụ thuộc Codex Desktop và dịch vụ scheduler. Không dùng reset credits hay mua quota.

Host có công cụ usage limits; kiểm tra ngày 09/12 cho phép ordinary usage. Không suy từ quota tài khoản rằng Harness2/proxy khác cũng hoạt động. Harness2 của prompt tiếp tục gần nhất thất bại và không có kết quả được chọn; một trial thành công của prompt trước chỉ cung cấp ý tưởng checkpoint đã được đọc, kiểm thử lại trên host và điều chỉnh trước khi áp dụng.

## Trạng thái tài nguyên

Orange Pi `orangepi@100.115.216.86` vẫn có Python PID 1868 khoảng 3.25 GiB RSS và còn khoảng 2.9 GiB MemAvailable tại lần kiểm tra. Người dùng xác nhận thiết bị được Antigravity sử dụng. Không dừng tiến trình, đổi cấu hình OS/ZRAM, checkout hay chạy benchmark trên board khi còn cạnh tranh. RAM được giải phóng đơn thuần không chứng minh thiết bị đã rảnh; cần kiểm tra workload và quyền sử dụng phiên đo trước inference. Có thể làm phần host nhẹ trong worktree độc lập.

## Các nhánh và việc đã làm

- `main` tại thời điểm bắt đầu: `bc0419c`, đã merge phần P1 của Phúc.
- `feat/m1-m2-report-20261209`: `677eb7b`, báo cáo/slides + calibration pilot + sửa semantics TTFT, draft PR #2.
- Pipeline mới `feat/pipeline-benchmark-checkpoint`, worktree `C:\Users\ADMIN\.codex\worktrees\slm-checkpoint\edge-slm-research`, tạo từ nhánh báo cáo, đã attach chat. Không sửa checkout ban đầu.
- Runner mới checkpoint sau mỗi prompt đã schema-validate. JSON ghi tempfile cùng thư mục, flush/fsync rồi replace; CSV replace riêng sau JSON. Kết quả trước prompt bị gián đoạn được giữ lại. Test gián đoạn prompt thứ hai đã thất bại trước sửa và đạt sau sửa; suite host 8/8 đạt.

## Giới hạn checkpoint và bước chạy kế tiếp

Checkpoint lưu kết quả hoàn thành, **chưa tự bỏ qua prompt cũ hoặc khôi phục session model**. Hai file JSON/CSV không phải một transaction; khi bị ngắt CSV có thể cũ hơn JSON, lúc đó dùng JSON làm nguồn. Mỗi lần invocation dùng đường dẫn output riêng; chạy lại cùng output có thể ghi đè prefix trước. Không chạy đồng thời vào một bộ output.

Ở lượt tiếp tục: fetch và kiểm tra nhánh/PR mới, xem worktree nào có thay đổi của người dùng, không reset hoặc checkout đè. Tiếp tục pipeline preflight tài nguyên và streaming TTFT trên nhánh riêng; hoàn thiện bằng tests host và raw-log contract. Sau khi board rảnh, xác minh đủ artifact/hash/version trước CPU 3B baseline và W8A8 NPU. Giữ W4A16 là blocker của SDK 1.3.1 trên RK3588; grouped W8A8 chỉ là thí nghiệm bổ sung cho tới khi phạm vi được duyệt.

Lịch tự dừng khi M1 và phần M2 khả thi đã có bằng chứng thiết bị, báo cáo/slides đã push, và blocker còn lại đã được báo rõ; không đánh dấu milestone hoàn tất nếu thiếu số đo. Không cập nhật host memories từ checkpoint này.
