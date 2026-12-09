# W8A8_G256 — checkpoint 09/12/2026

## Trạng thái mới nhất: board COMPLETED

G256 đã đủ1warm-up+5measured, runnerexit0, statusCOMPLETED,128callback tokens/256input từnglượt, card1driverRKNPU, nativeW8A8_G256/runtime1.3.1/driver0.9.8. Hostsession38179 kết thúc và đã thu kết quả; không chạy lại. Rawlogs/callbacks/telemetry/configuration, summary và comparison ở `results/experiment_w8a8_g256_20261209/`. Summarizer tái kiểm counts/timing/device/alignedtelemetry;23tests đạt.

MedianTTFT3.243714332s, intertoken4.4826152364tok/s, peakRSS3.3350563GiB, peaksystem4.6056137GiB, peaktemp64.692C. NormalW8A8 trước đó1.69868s/6.96912tok/s/3.10262GiBRSS. G256 chạy được nhưng chậm hơn và RSS cao hơn trong protocol này; chưa có điểm chất lượng, không kết luận G256 chất lượng hơn/kém. Không random thứ tự và chưa kiểm soát DVFS/nhiệt đầy đủ.

Ưu tiên tiếp theo M1: đủ8cores ổn định + clock/affinity, hiệu chỉnh memorybudget/units và ZRAM, đối chiếu tiêu chí model của proposal/worksheet. Hai cấu hình NPU Qwen(W8 thường/G256) đã có bằng chứng thực; chưa tự công nhận toànM2 nếu đề cương bắt buộc thêmLlama3.2. Không sửa slides theo yêu cầu người dùng. Các trạng thái RUNNING và hướng dẫn deploy bên dưới là lịch sử đã được thay thế.

## Cập nhật 09/12 03:12UTC — conversion hoàn tất

Conversion COMPLETED exit0, hostsession69102 đã thu kết quả. Artifact3922047132bytes, SHA256a50ef33529e21aa96a2ab1d0d575d4fe70a1753467024170c19a5e00074caf7e. Đã hash lại fileWSL, transferboard và hashboard khớp. Receipts/rawlog/manifest trong `results/experiment_w8a8_g256_20261209/converted/`. Không chạy lại conversion. Không có swap tạm để cleanup.

Đã kiểm board rảnh, temp48.076C, chatserviceinactive; khởi chạy wrapper driver-aware cùngbinary/prompt tại `npu_g256_v1`, hostsession38179. Tiến trình guard đang xác minh hash rồi chạy 1+5 lượt. Đọc actual configuration/runtime/runs trước quyết định; không chạy trùng và không nhận inference thành công khi chưa đủ bằng chứng.

M1 phát hiện quan trọng: policy0(littlecores) scaling_min_freq=scaling_max_freq=1800000kHz dù governorondemand, trong khi policy4/6 min408000,max2256000. Không kết luận nguyên nhân nhiệt từ snapshot này; cần lưu cấu hình và thử frequency cap/loweringmin có kiểm soát, hoàn nguyên sau thử. Không tìm thấy quạt qua lần liệt kê hwmon sơ bộ, chưa chứng minh không có quạt. Ưu tiênM1/M2, chưa sửa slide.

## Ưu tiên mới nhất của người dùng

Tạm dừng sửa/build/render slides. Ưu tiên giải quyết và kiểm chứng M1/M2 trước; sau đó mới tổng hợp plan và nội dung lên slides. PR#6 giữ nguyên trong giai đoạn này. Việc cập nhật slide ngay sau G256 trong checkpoint cũ dưới đây đã bị thay thế. Automation đã cập nhật cả ưu tiên này và công việc M1; không kết thúc chỉ vì G256 xong khi M1 vẫn còn việc khả thi.

Kiểm tra M1 lúc 09/12 02:28UTC: board có ZRAM0 lzo-rle,4157370368bytes,priority5; algorithms khả dụng lzo/lzo-rle/zstd, chưa cólz4; không reset ZRAM đang dùng để khớp tài liệu. Governor ondemand trên3policies, các coolingdevice được đọc là GPU/cpufreq, chưa xác nhận quạt điều khiển được. Cần tìm điều kiện8CPU ổn định dướiguard80C và clock/affinity evidence; đồng thời thống nhất budget6500000000bytes với docs/config đang6.5GiB, hiệu chỉnh dự toán bằng số đo thực và đối chiếu đủmodel theo đề cương. Không tự thu hẹp tiêu chí hoặc coi giới hạn là hoàn tất.

## Trạng thái mới nhất

RUNNING conversion trong WSL. Nhánh `feat/experiment-w8a8-g256`, worktree `C:/Users/ADMIN/.codex/worktrees/slm-w8a8-g256/edge-slm-research`. Wrapper đã mở rộng G256; 23 tests đạt. Commit c49dd9f đã push. Host session69102 chỉ là tham chiếu; receipt/process thực là nguồn trạng thái. Không khởi chạy trùng.

- Job wrapper PID400, child524 ở lúc bắt đầu, cần kiểm lại PID/command trước khi dùng.
- Output `/home/qnhat/.local/share/slm-edge-runs/20261209/pinned_w8a8_g256_3b`.
- Env `/home/qnhat/.local/share/slm-edge-runs/20261209/rkllm-env`.
- Source HF `/mnt/c/Users/ADMIN/_Project/SLM_edge_device/.runtime/pinned_20261209/hf_model`, revision aa8e72537993ba99e69dfaafa59ed015b17504d1; source/calibration hashes verified, actual toolkit1.3.1.
- Same calibration pilot24, CPU auto float32, hybrid_rate0, optimization0, context2048, 3NPUcores. Chỉ dtype đổi so W8 thường/G128. Dùng swap WSL mặc định4GiB, không tạo swap tạm; guard theo wrapper --allow-local-swap, không đổi WSLconfig/ZRAM/driver.
- Snapshot đang chạy: RSS peak15443951616 bytes, available672649216, swap_used35074048. Đây là host conversion, không phải RAM board.

## Phạm vi và bằng chứng đã có

Người dùng bỏ W4A16, cho phép định dạng khác. Xem m2_scope_decision_20261209.md. W8 thường đủ5 lượt, không chạy lại. G128 conversion thành công nhưng board INIT FAILED IOVA -12/dma map3085697024, exit3, 0 lượt; raw evidence đã push768b9fb. Không retry G128 hoặc công nhận throughput G128.

## Tiếp tục

1. Kiểm Git/process/receipt/log thực, thu completion và manifest/hash, giữ raw bytes. Nếu job guard/SDK lỗi, ghi nguyên trạng trước khi quyết định phương án khác. Không chạy model nhỏ thay3B.
2. Khi G256 conversion COMPLETED, hash và transfer tên riêng board `/home/orangepi/slm_codex_runs/20261209/models/pinned-w8a8-g256-3b.rkllm`, đối chiếu hash sau transfer.
3. Chờ board rảnh, servicechat vẫn inactive; không dừng workload không biết. Upload runner driver-aware, chạy `/home/orangepi/slm_codex_runs/20261209/token_event_benchmark` với cùng prompt256IDs, output128, context512, 1warm-up+5measured; wrapper lock `/tmp/slm-research-benchmark.lock`, guard6500000000bytes/80C. Log riêng `npu_g256_v1`. Không ghi đè kết quả cũ. Card1 và renderD129 là cùng RKNPU device; xác minh sysfs driver, không hardcode displaycard0.
4. Hash model/lib/binary/prompt, lưu native version/dtype, raw callbacks/runs và telemetry. Chỉ summary COMPLETED khi đủ counts/time/device/resources/exit0. Nếu init fail thì ghi0runs, không tính TPS.
5. Commit/push pipeline riêng, cập nhật report branch `feat/report-w8a8-g128` (15 slides hiện ghi G256 đang chuyển đổi) và render PowerPoint/inspect. Tên nhánh report phản ánh lịch sử G128, nội dung hiện hành gồm phạm vi mới + lỗi init + ứng viên G256.
6. Sau biến thể mới được kiểm chứng và báo cáo push, hoặc blocker trong phạm vi không giải được sau đánh giá hữu ích, kết thúc automation tránh lặp vô hạn. Không giữ W4 làm blocker. Chất lượng60câu/context sweep thuộc M3.
