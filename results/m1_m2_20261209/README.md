# Bằng chứng kiểm tra ngày 09/12/2026

- `board_snapshot.json`: đọc trực tiếp Orange Pi qua SSH bằng `benchmarks/capture_board_state.py`; không thay đổi dịch vụ, ZRAM, clock, không chạy inference. Thời gian JSON là UTC, ngày báo cáo là Asia/Saigon. Một tiến trình Python lớn đang dùng RAM nên đây không phải OS idle baseline.
- `calibration_build_receipt.json`: đầu ra build corpus pilot bằng tokenizer đúng model revision; không tải trọng số và không chuyển đổi RKLLM.
- `verification.json`: receipt kiểm tra host; không phải kết quả hiệu năng model.

P0 `sample_benchmark_results.*` trong thư mục khác là dry-run lịch sử. Trường TTFT cũ trong sample/log không được dùng để báo cáo TTFT thật. Dung lượng vendor ghi MB chưa được xác nhận là MiB/RSS.
