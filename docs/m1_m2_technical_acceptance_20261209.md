# M1 và M2: nghiệm thu kỹ thuật ngày 09/12/2026

## Kết luận và phạm vi

Đã hoàn thành các đầu ra kỹ thuật của M1/M2 với Qwen2.5-3B-Instruct, revision `aa8e72537993ba99e69dfaafa59ed015b17504d1`, theo phép đo resident, context 512, đầu vào 256 token và đầu ra 128 token. Mỗi cấu hình có một lượt làm nóng và năm lượt đo.

Đề cương gốc và task P0-01 cho phép chọn **Qwen hoặc Llama**, không bắt buộc cả hai. Người dùng đã bỏ W4A16 và cho phép định dạng thay thế. Hai cấu hình RKLLM chạy thành công là **W8A8 và W8A8_G256**. Driver được giữ nguyên.

Đây chưa phải nghiệm thu toàn đề tài. Chất lượng 60 câu, khảo sát context và stress 15 lượt thuộc M3/M4. Tiêu chí tổng thể chạy context 2048 dưới 6,8 GB cũng chưa được chứng minh bằng các lượt context 512 này.

## Kết quả đã kiểm chứng

| Cấu hình | Số lượt | TTFT median (s) | Intertoken (tok/s) | Peak RSS (GiB) | Peak system (GiB) | Nhiệt đỉnh (°C) |
|---|---:|---:|---:|---:|---:|---:|
| CPU Q4_K_M | 5 | 16.528 | 4.586 | 3.680 | 3.178 | 63.769 |
| CPU Q8_0 | 5 | 10.178 | 3.838 | 5.156 | 4.366 | 66.538 |
| NPU W8A8 | 5 | 1.699 | 6.969 | 3.103 | 4.389 | 66.538 |
| NPU W8A8_G256 | 5 | 3.244 | 4.483 | 3.335 | 4.606 | 64.692 |

Nguồn: [bảng CSV](../results/m1_completion_20261209/comparison_four_configs.csv), [JSON](../results/m1_completion_20261209/comparison_four_configs.json) và raw events/telemetry trong các thư mục thực nghiệm.

CPU chạy T8/TB8, ghim nghiêm ngặt vào lõi 0–7, giới hạn tối đa 1,2 GHz và poll 0. Replay từng bản ghi chứng minh thời gian CPU tăng trên luồng có affinity một lõi cho cả tám lõi ở đủ 12 lượt. Xung sysfs quan sát từ 408 đến 1200 MHz. Cấu hình xung đã hoàn nguyên, được xác nhận bằng lần đọc sysfs độc lập. Đây là baseline tám lõi phù hợp điều kiện tản nhiệt, không phải hiệu năng tám lõi ở xung tối đa mặc định. Baseline T2/TB1 cũ được giữ nguyên, không trộn vào bảng mới.

NPU dùng ba lõi, helper CPU 4–7 với chính sách xung gốc. G256 chậm hơn và có RSS cao hơn W8A8 thường trong phép thử này; chưa có kết luận về chất lượng. Không quy toàn bộ khác biệt cho riêng backend hoặc riêng quantization.

TTFT CPU tính từ request HTTP loopback đến token event; NPU tính từ lời gọi rkllm_run đến callback. Cả hai loại trừ nạp model. Intertoken throughput dùng 127 khoảng thời gian giữa 128 token. CPU có cổng làm nguội trước mỗi lượt, trong khi NPU thực hiện batch native liên tiếp; nhiệt và DVFS chưa được cô lập hoàn toàn.

## Đối chiếu task

| Task | Kết quả kỹ thuật | Bằng chứng |
|---|---|---|
| P1-01 | Hai GGUF cùng source/tokenizer, có hash sau transfer | `results/board_baseline_20261209/hf_verified.json`, `gguf_rebuilt_manifest.json` |
| P1-02 | OS/ZRAM snapshot, tám lõi, clock/affinity trước–trong–sau | `cpu_8core_audit.json`, `board_after_cpu8.txt` |
| P1-03 | Workbook live hiệu chỉnh, thống nhất 6,5 GB SI | `empirical_memory_budget.xlsx` |
| P1-04/05 | Mỗi GGUF đủ 1+5 lượt, CPU only, guard RAM/nhiệt | `cpu_8core_cap1200_v1/` |
| P1-06 | So dự toán với RAM hệ thống, tách RSS | `empirical_memory_model.json`, `workbook_native_verification.json` |
| P2-01 | Pilot 24 mẫu VI/EN, 12 chủ đề, hash/source/tokenizer và tách tập 60 câu | `datasets/calibration_pilot_manifest.json` |
| P2-02 | Toolkit/runtime 1.3.1, driver 0.9.8, thiết bị RKNPU thực | Hai thư mục NPU bên dưới |
| P2-03/04 | W8A8/G256 đều convert, deploy và inference; W4 đã được bỏ | Manifests và raw runtime logs |
| P2-05 | Mỗi NPU đủ 1+5 lượt, 256/128 token, hash/device/guard | `npu_summary.json` từng cấu hình |
| P2-06 | Bảng bốn cấu hình, cùng source và input IDs | `comparison_four_configs.csv`, `.json` |

Các bằng chứng CPU, workbook và bảng so sánh nằm trong `results/m1_completion_20261209/`. NPU thường ở `results/npu_pinned_20261209/`; G256 ở `results/experiment_w8a8_g256_20261209/`. [Receipt nguồn yêu cầu](../results/m1_completion_20261209/requirements_source_receipt.json) lưu các đoạn đề cương và task đã đối chiếu. [Acceptance JSON](../results/m1_completion_20261209/milestone_acceptance.json) ghi phạm vi máy đọc được.

## Ngân sách RAM và ZRAM

Trần là **6.500.000.000 bytes = 6,053596735 GiB**, không phải 6,5 GiB. Linux thấy 7,743706 GiB. [Workbook hiệu chỉnh](../results/m1_completion_20261209/empirical_memory_budget.xlsx) thay giả định OS 0,55 GiB/runtime 0,45 GiB bằng hệ thống trước nạp tối đa 1,276333 GiB và residual hệ thống fit từ số đo 0,086919 GiB.

Residual này **không phải scratch runtime được cô lập**: nó còn chứa ảnh hưởng residency, page cache, ZRAM và overhead. RSS còn dư khoảng 1,865/2,078 GiB so với tệp weights cộng KV payload. Không đồng nhất phần dư RSS với phần dư hệ thống và không cộng RSS vào Peak system.

Tại context 512, dự toán Q4 là 3,178192 GiB, thực đo 3,178192 GiB; dự toán Q8 là 4,440668 GiB, thực đo 4,365814 GiB. Khớp Q4 là hiệu chuẩn trong mẫu, không phải kiểm chứng độc lập. Context dài hơn chỉ là ngoại suy và cần đo ở M3. KV FP16 có payload lý thuyết 36 KiB/token; cache Q8 trong workbook đã tính overhead block 34/32 nhưng chưa được chạy thực.

Workbook nguồn có dấu `=` không hợp lệ trong OOXML formula dù vẫn hiện cached values. Bản hiệu chỉnh chuẩn hóa công thức và được kiểm trên bản sao bằng Microsoft Excel 16: tính lại, đổi context 512→1024, xóa/đặt zero context, thử hai phía ngưỡng và khôi phục đầu vào. Kiểm công thức/font đạt; cả ba tab và vùng dữ liệu mới đã được render, xem trực tiếp. Template P1 cũ được giữ làm lịch sử.

ZRAM0 hiện dùng lzo-rle, disksize 4.157.370.368 bytes, khoảng 3,872 GiB và bằng 50% MemTotal; priority 5. Dịch vụ orangepi-zram-config hoạt động. Snapshot sau CPU ghi logical data 661.438.464 bytes, compressed 208.677.917 bytes và physical total 220.102.656 bytes. Không cộng disksize vào RAM vật lý và không reset swap đang dùng để ép LZ4. Có snapshot trước/sau, chưa có trace ZRAM vật lý liên tục đầy đủ cho từng lượt CPU.

## Giới hạn và bàn giao

- Chỉ có một prompt hiệu năng cố định và năm lượt/cấu hình, thứ tự không random. Chưa đánh giá chất lượng, năng lượng, context dài hoặc stress hội thoại.
- CPU có giới hạn xung; NPU dùng clock profile khác. Hai wrapper có phạm vi TTFT và chu kỳ làm nguội khác nhau.
- Peak CPU trong bảng là peak của cửa sổ generation. Load có guard nhưng chưa lưu peak liên tục riêng. Summary NPU có cả per-run và all-phase.
- Chưa có reproduction bởi thành viên khác. Đã thực hiện replay raw evidence độc lập và kiểm Excel native trên host; không gán người khác đã review.
- Worksheet/proposal Google chưa sửa; trạng thái các ô ngoài có thể cũ. Phạm vi và kết quả kỹ thuật hiện hành được lưu trong repo.
- Slides được giữ nguyên trong giai đoạn thực nghiệm. Sau hồ sơ nghiệm thu kỹ thuật này mới tổng hợp plan/nội dung báo cáo và cập nhật một lần.
