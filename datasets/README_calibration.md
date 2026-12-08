# P2-01 — Calibration pilot v1

24 đoạn tự biên soạn cho dự án, 12 chủ đề, 12 VI + 12 EN, được cấp CC0-1.0 cho phần corpus mới. Không thay đổi giấy phép của evaluation datasets hoặc model. Không lấy câu hỏi/đáp án evaluation để tạo calibration.

`calibration_pilot_v1.json` đúng cấu trúc JSON list `{input, target}` của RKLLM SDK 1.3.1 tr.20. Input dùng chat template chính model Qwen2.5-3B-Instruct tại revision đã pin. Manifest lưu token counts, nguồn từng sample, SHA256, version và giới hạn. Các mẫu ngắn 90–124 input tokens phù hợp smoke/pilot, chưa đại diện cho context dài hay phân phối triển khai.

```bash
python datasets/build_calibration_pilot.py
python setup/quantization/convert_rkllm.py --model-dir /path/to/pinned/Qwen2.5-3B-Instruct --dtype w8a8 --platform rk3588 --num-npu-core 3 --max-context 4096 --dataset datasets/calibration_pilot_v1.json --out-dir models/rkllm/pilot-v1
```

Chuyển đổi cần Linux x86_64 + toolkit đã pin; lệnh trên là hướng dẫn, chưa chạy trong báo cáo này. Manifest conversion hiện tại phải được lưu cùng manifest calibration và model. Đo độ nhạy 24/48/96 mẫu và đánh giá độc lập trước khi chọn tập chính thức. Kiểm tra trùng 10 từ liên tiếp trên cả hai bộ prompt evaluation không thay thế kiểm tra rò rỉ ngữ nghĩa hay phân tích phân phối.
