# Plan và nội dung báo cáo M1/M2

Quan hệ trình bày: nhóm nghiên cứu báo cáo kỹ thuật với giảng viên hướng dẫn. Bản tổng hợp này được viết sau khi M1/M2 đã có nghiệm thu kỹ thuật tại commit993877e; không cập nhật slides theo từng kết quả trung gian.

## Mạch báo cáo

1. Nêu phạm vi đã đạt: một model Qwen3B, hai GGUF CPU tám lõi và hai RKLLM chạy thực. Giữ rõ giới hạn context 512 và thay đổi W4A16 đã được người dùng chấp thuận.
2. Cho xem bằng chứng: source/hash, protocol, CPU time/affinity, clock, nhiệt và hoàn nguyên cấu hình. Không chỉ báo tham số threads8.
3. Giải thích M1: kết quả CPU, trần6.5GB SI, mô hình RAM đã hiệu chỉnh và ZRAM. Phân biệt fitted system residual với runtime scratch, file size với RSS và system memory.
4. Giải thích M2: hai artifact W8A8/G256, G128 init lỗi được giữ làm bằng chứng giới hạn. So bốn cấu hình bằng raw token timing, không quy toàn bộ chênh lệch cho backend.
5. Áp dụng: W8A8 thường là lựa chọn hiệu năng tạm thời trong protocol hiện có. Chưa chọn cấu hình tối ưu chất lượng cho sản phẩm.
6. Kế hoạch tiếp: M3 context/quality, M4 nhiệt và hội thoại dài; nêu bằng chứng cần để đóng từng phần. Không trình bày kế hoạch như kết quả đã chạy.

## Storyboard dự kiến

| Trang | Takeaway | Artifact |
|---|---|---|
|1|M1/M2 có bằng chứng thiết bị|Cover với phạm vi cụ thể|
|2|Đã đạt đầu ra kỹ thuật, còn M3/M4|Bảng phạm vi nghiệm thu|
|3|Nguồn và protocol đã khóa|Bốn khối thông số có provenance|
|4|Cả tám lõi thực sự tham gia|Ma trận lõi 0–7 và CPU-time evidence|
|5|Cấu hình tám lõi mới giữ dưới guard nhiệt|Biểu đồ nhiệt đỉnh và lịch sử guard|
|6|Q8 chờ đầu ngắn hơn, Q4 decode nhanh hơn|Bảng CPU median/IQR|
|7|Ngân sách RAM dùng đúng đơn vị|Bảng thành phần và trần SI/IEC|
|8|Hiệu chuẩn 512 giải thích số đo, chưa kiểm context dài|Biểu đồ dự toán/PeakSystem|
|9|RSS và system memory cần đọc riêng|Biểu đồ nhóm bốn cấu hình|
|10|ZRAM logical và physical khác nhau|Biểu đồ snapshot sau CPU|
|11|W8/G256 chạy thành công, G128 init lỗi|Ma trận artifact/board/device|
|12|W8 thường có TTFT thấp nhất trong phép đo|Biểu đồ TTFT bốn cấu hình|
|13|G256 không cải thiện tốc độ trong protocol này|Biểu đồ intertoken throughput|
|14|Giới hạn quyết định cách diễn giải|Bảng bằng chứng/điều chưa biết|
|15|M3/M4 có kế hoạch và đầu ra kiểm chứng|Ma trận công việc và gate|
|16|Bàn giao raw evidence và bước tiếp theo|Checklist và lựa chọn hiệu năng tạm thời|

## Kế hoạch tiếp theo, chưa thực hiện

- **M3 context:** đo512/1024/2048/4096, cả prompt và generation trong context. ArtifactRKLLM hiện max-context2048; cần graph tương thích trước thử4096. Thu RAM, logical/physicalZRAM, latency và lỗi; không suy an toàn từ đường ngoại suy workbook.
- **M3 chất lượng:** cùng bộ60câu đã khóa, rubric15câu/nhóm, giữ tách calibration. Q8 CPU là tham chiếu lượng tử hóa, không phải FP16 ground truth. Lưu rawanswers, điểm từng câu và lỗi lặp/format/logic.
- **M4 nhiệt:** tách từng yếu tố tản nhiệt, frequency/governor, polling và số luồng. Lưu clock và cấu hình trước/sau; không nhận hiệu ứng nhân quả từ các thay đổi gộp.
- **M4 hội thoại:** stress 15 lượt tích lũy lịch sử, đo RAM/TTFT/nhiệt mỗi lượt và theo dõi giải phóng cache. Đóng gói demo sau khi chọn cấu hình bằng cả hiệu năng và chất lượng.

Mỗi hình phải đọc được trong10giây, dùng dữ liệu thật và shapes/charts chỉnh sửa được. Speaker notes nêu phạm vi đo và giới hạn; claim ledger truy vết source, không dùng kết quả model nhỏ hoặc dry-run. Render bằng PowerPoint và kiểm từng trang trước push.
