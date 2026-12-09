# W8A8_G256 — checkpoint 09/12/2026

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
