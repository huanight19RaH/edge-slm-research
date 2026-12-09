# NPU W8A8 từ source đã pin — 09/12/2026

- `guard_stopped/`: lần chuyển đổi đầu được guard dừng khi available RAM WSL dưới1 GiB. Không gọi đây là OOM hoặc artifact thành công.
- `converted/`: lần chuyển đổi tiếp theo COMPLETED, source10 file hashes, calibration24 mẫu, actual toolkit1.3.1 / torch2.6.0+cpu. Tệp cuối3,749,534,180 bytes, SHA256 `38fda31f5fa384dfc7abd4ba22b0711473b282693a8ab652e10c7bb4a03cb057`. Toolkit CPU tự đổi requested FP16 sang FP32; raw log giữ thông báo này.
- `environment_freeze.txt`: dependency versions thực tế. AutoGPTQ cài với `BUILD_CUDA_EXT=0`; pipeline này dùng quantization normal trên CPU, không phải GPTQ CUDA.
- `wsl_swap_cleanup.txt`: swap dự phòng16 GiB riêng trên WSL đã swapoff và xóa sau conversion. Không thay swap/ZRAM trên Orange Pi.
- `npu_baseline_v1/`: C++ ghi đủ6 run (warm-up +5) với callback128 và prefill256, nhưng Python monitor gặp PermissionError khi process fd directory chuyển trạng thái lúc child kết thúc. File configuration vẫn RUNNING vì chưa ghi final; đây là trạng thái receipt bị gián đoạn, không chứng minh process còn sống. Attempt này không được dùng cho summary cuối.
- `npu_baseline_v2/`: chạy lại đủ warm-up + 5 lượt, child exit0, mọi token/perf/resource check đạt. Validator cũ chỉ chấp nhận renderD129 nên đánh INCOMPLETE khi SDK mở card1. Probe sysfs xác minh card1 và renderD129 cùng `fdab0000.npu`, driverRKNPU. `device_adjudication.json` kiểm lại toàn bộ raw events/exit/telemetry/native identity và hash từng input, công nhận COMPLETED_AFTER_DRIVER_MAPPING_AUDIT. Configuration gốc giữ nguyên. `npu_summary.json` chỉ nhận sau audit này; validator mới nhận driver thực thay vì hardcode tên node.

Runtime native log xác nhận RKLLM1.3.1, driver0.9.8, platformRK3588, graphW8A8,3 NPU cores; helper CPU cores[4,5,6,7]. Các benchmark CPU có T2/TB1 và loopback HTTP, nên phép đối chiếu phản ánh cấu hình triển khai khác nhau, không cô lập riêng hiệu ứng NPU. Throughput intertoken được tính trên127 khoảng giữa128 callback/token events; native timing và vendor memory MB được giữ riêng.

Weights/model binary nằm ngoài Git; source, hashes, receipt, callback events và telemetry được lưu trong repo. Pilot calibration chưa là bằng chứng bảo toàn chất lượng;60 câu đánh giá thuộc milestone3 chưa chạy. W4A16 vẫn unsupported trên RK3588 SDK1.3.1.

`.gitattributes` cục bộ giữ nguyên byte của evidence, tránh Git tự đổi LF/CRLF làm sai SHA256 receipt trên Windows. Đây không phải chỉnh sửa số đo. Các source file đã được hash và kiểm tra lại từ staged Git blobs trước khi commit.
