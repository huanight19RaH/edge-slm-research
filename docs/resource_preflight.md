# Pipeline kiểm tra tài nguyên trước benchmark

Nhánh riêng `feat/pipeline-resource-preflight`, dựa trên nhánh báo cáo M1–M2. Không sửa hay khởi chạy model trong checkout Antigravity. Script chỉ đọc procfs và cảm biến nhiệt, lấy mẫu CPU khoảng một giây; không cài package, không ghi file vào board, không dừng dịch vụ hoặc đổi ZRAM.

```powershell
Get-Content benchmarks/resource_preflight.py -Raw | ssh -o BatchMode=yes -o ConnectTimeout=8 orangepi@100.115.216.86 python3 -
```

Kết quả JSON và mã thoát:

- `WAIT`, exit 2: còn workload cạnh tranh, thiếu RAM dự toán hoặc nhiệt độ cao.
- `INCONCLUSIVE`, exit 3: chưa có đủ dữ liệu RAM, kiến trúc ARM64, nhiệt độ hoặc inventory tiến trình.
- `ELIGIBLE_FOR_OWNERSHIP_CHECK`, exit 0: qua bước sàng lọc tài nguyên, **chưa tự cho phép chạy inference**. Cần xác minh Antigravity đã ngừng dùng board và có phiên đo độc quyền, rồi kiểm tra lại sát thời điểm chạy. Không có khóa liên tiến trình phối hợp với Antigravity nên không thể chứng minh quyền sử dụng board chỉ từ một snapshot.

Mặc định dự trù thêm 4 GiB, nhiệt độ dưới 55°C và tổng dùng RAM dự phóng dưới 6.5 GB SI (đúng trần6.5GB SI trong đề cương gốc, đã đối chiếu09/12). Đây là giả định kế hoạch, không phải số đo Peak RAM 3B. Điều chỉnh dự trù theo artifact/context/runtime trước mỗi thí nghiệm; không gọi màn hình preflight là bảo đảm chống OOM.

Phát hiện ứng viên workload theo tên llama/RKLLM/Antigravity, Python RSS >=256 MiB hoặc CPU >=10% một core. Không thu thập command line, environment hay credentials. Ngưỡng này là heuristic, có thể bỏ sót tác vụ chờ hay tăng RAM ngay sau snapshot; vì vậy vẫn cần kiểm tra quyền sử dụng và theo dõi liên tục khi chạy. Tiến trình mới giữa hai sample làm inventory chưa đủ chắc chắn. Output chỉ giữ process dùng >=64 MiB, CPU >=10%, hoặc tên runtime; quyết định được tính trên toàn inventory trước khi lọc output.

## Kết quả trực tiếp

`results/resource_preflight_20261209.json`: chạy chỉ đọc trên Orange Pi, trả `WAIT` vì Python PID 1868 vẫn dùng khoảng 3.25 GiB RSS và thiếu headroom cho dự trù. Không inference hoặc mutation trên board. Suite nhánh này: 11 tests đạt; nhánh checkpoint độc lập có 8 tests đạt.

## Lượt lịch tiếp theo

Automation heartbeat `b44da5c5-551a-4ce6-b7f9-6e62ffce54ca` đang ACTIVE mỗi giờ trong chat hiện tại. Fetch/checkpoint ở nhánh `feat/pipeline-benchmark-checkpoint`; kiểm tra lại nhánh/PR để tránh làm trùng việc. Khi tài nguyên còn bận chỉ làm host nhẹ trong worktree riêng. Không coi exit 0 của script là đã được phép lấy thiết bị từ Antigravity.
