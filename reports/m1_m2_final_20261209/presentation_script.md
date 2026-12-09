# Kịch bản báo cáo M1/M2

## Trang 1: M1/M2: từ triển khai đến bằng chứng thiết bị

Mở bằng hai đầu ra đã đạt: CPU tám lõi và hai định dạng NPU. Chỉ đây là phạm vi M1/M2 tại context512; chất lượng và nghiệm thu toàn đề tài còn ở M3/M4. W4 đã được người dùng bỏ.

Nguồn: Nguồn: results/m1_completion_20261209/comparison_four_configs.json. Thời lượng: 35giây.

## Trang 2: Đã đạt đầu ra kỹ thuật của M1 và M2

Chỉ vào từng hàng M1, M2 rồi M3/M4. Đề cương cho chọn Qwen hoặc Llama, nhóm đã khóa Qwen3B. M1 có giới hạn xung được ghi rõ; M2 thay W4 bằng G256 đã chạy thực.

Nguồn: Nguồn: milestone_acceptance.json; requirements_source_receipt.json. Thời lượng: 50giây.

## Trang 3: Nguồn model và phép đo đã được khóa

Đi từ revision đến runtime và input IDs. Mười tệp nguồn đã hash khớp, sau chuyển board lại kiểm checksum. Hai backend cùng nguồn nhưng khác quantization; không coi là phép đo riêng tác động backend.

Nguồn: Nguồn: hf_verified.json; GGUF/RKLLM manifests; configuration.json từng run. Thời lượng: 50giây.

## Trang 4: Cả 8 lõi đều có thời gian CPU tăng

Chỉ vào tám ô lõi. Các ô biểu diễn CPU time tăng trên luồng ghim vào một lõi, không phải 100% utilization. Cả hai model, gồm warm-up, đều có đủ tám lõi ở12/12 lượt. Xung đọc qua sysfs.

Nguồn: Nguồn: cpu_8core_audit.json; cpu-observations-00…05.json từng GGUF. Thời lượng: 50giây.

## Trang 5: Cấu hình 8 lõi mới giữ dưới guard nhiệt

Chỉ hai cột nhiệt rồi ngưỡng80°C. Lượt T4 cũ dừng tại80,384°C. Profile mới đổi cùng lúc số luồng, capxung và polling; chưa ablation để quy nguyên nhân cho riêng một thay đổi. Cấu hình gốc đã khôi phục.

Nguồn: Nguồn: CPU8 summary; cpu_baseline_v2/Q4_K_M/guard-failure-00.json. Thời lượng: 50giây.

## Trang 6: Q8 chờ đầu ngắn hơn, Q4 decode nhanh hơn

Đọc TTFT rồi throughput. Trong cùng profile tám lõi, Q8 phản hồi đầu sớm hơn nhưng Q4 sinh tiếp nhanh hơn. Không trộn số T2/TB1 cũ vào bảng. IQR chỉ từ năm lượt một prompt, chưa khái quát mọi tác vụ.

Nguồn: Nguồn: results/m1_completion_20261209/cpu_summary.json; raw CPU evidence. Thời lượng: 50giây.

## Trang 7: Ngân sách RAM dùng đúng đơn vị

Giải thích trần6,5GB SI khác6,5GiB. Bảng cộng các thành phần của mô hình hệ thống. Dư fit0,0869GiB chứa ảnh hưởng cache/ZRAM; không phải lượng scratch runtime đã được đo riêng.

Nguồn: Nguồn: empirical_memory_model.json; workbook_native_verification.json. Thời lượng: 50giây.

## Trang 8: Hiệu chuẩn 512 giải thích số đo hệ thống

Chỉ Q4 khớp và Q8 còn khoảng0,075GiB dư dự toán. Đây là hiệu chuẩn trong mẫu. Đổi context trong Excel chỉ kiểm công thức, không thay thử nghiệm context dài trên board. Workbook đã được tính lại bằng Excel16.

Nguồn: Nguồn: empirical_memory_model.json; workbook_native_verification.json. Thời lượng: 50giây.

## Trang 9: Đọc riêng RSS và RAM hệ thống

Phân biệt hai màu RSS và system used. RSS chứa file-backed pages, trong khi system used dựa vào total−available. Không cộng hai cột. CPU peak thuộc generation; NPU còn có all-phase riêng trong JSON.

Nguồn: Nguồn: results/m1_completion_20261209/comparison_four_configs.json. Thời lượng: 50giây.

## Trang 10: ZRAM: dung lượng logic và RAM vật lý

Giải thích logical data, compressed và total physical. Disksize khoảng3,872GiB là dung lượng logic của thiết bị, không cộng thành RAM vật lý. Snapshot sau CPU ghi total physical khoảng0,205GiB; chưa có trace liên tục đủ từng lượt.

Nguồn: Nguồn: results/m1_completion_20261209/board_after_cpu8.txt. Thời lượng: 50giây.

## Trang 11: W8 và G256 đã chạy thành công trên NPU

Đọc hai hàng thành công trước, rồi G128 thất bại. G128 có artifact nhưng init lỗi IOVA nên có0lượt, không có tốc độ hợp lệ. W8/G256 đều có native dtype và RKNPU evidence; driver không đổi.

Nguồn: Nguồn: manifests và runtime logs của W8,G128,G256; npu_summary.json. Thời lượng: 50giây.

## Trang 12: W8 thường có TTFT thấp nhất trong phép đo

Chỉ cột W8 thấp nhất và bốn số bên phải. Đây là so cấu hình triển khai: CPU bị cap1,2GHz, NPU helper dùng clock gốc; TTFT HTTP và callback khác phạm vi. Không gọi đây là speedup backend đã cô lập.

Nguồn: Nguồn: results/m1_completion_20261209/comparison_four_configs.json. Thời lượng: 50giây.

## Trang 13: G256 chưa cải thiện tốc độ trong protocol này

Chỉ W8 và G256. G256 chậm hơn và có RSS cao hơn trong protocol này. Chưa có điểm chất lượng nên giữ G256 làm đối chứng M3; chưa đánh giá mô hình tốt hơn toàn diện.

Nguồn: Nguồn: results/m1_completion_20261209/comparison_four_configs.json. Thời lượng: 50giây.

## Trang 14: Giới hạn quyết định cách diễn giải

Nêu một prompt, thứ tự không random, khác profile xung và chu kỳ nhiệt. Đã replay raw evidence và kiểm Excel native; chưa gán thành viên khác đã reproduction. Context dài, quality và stress vẫn chưa chạy.

Nguồn: Nguồn: milestone_acceptance.json; giới hạn của protocol và nguồn yêu cầu. Thời lượng: 50giây.

## Trang 15: M3/M4 có kế hoạch và đầu ra kiểm chứng

Thứ tự đề xuất là context và quality trước, sau đó tối ưu nhiệt và hội thoại. Graph RKLLM hiện max2048 nên4096 cần artifact tương thích. Q8 CPU là tham chiếu quantized, không phải FP16 ground truth. Plan chưa có kết quả.

Nguồn: Nguồn: đề cương M3/M4; report_plan.md; giới hạn graph RKLLM hiện tại. Thời lượng: 50giây.

## Trang 16: Bàn giao bằng raw evidence và bước tiếp rõ

Chốt lựa chọn hiệu năng tạm thời là W8 thường. Không chọn cấu hình sản phẩm chỉ từ tốc độ. Bàn giao raw logs, hash, workbook và plan; review nhóm có thể dựa trên hồ sơ kỹ thuật đã push.

Nguồn: Nguồn: technical acceptance993877e; manifests,rawlogs và các bảng kèm theo. Thời lượng: 40giây.
