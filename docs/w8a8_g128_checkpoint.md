# Thí nghiệm W8A8_G128 — checkpoint 09/12/2026

## Trạng thái mới nhất: board INIT FAILED

Artifact đã transfer và hash khớp. Runner driver-aware quan sát card1/RKNPU nhưng rkllm_init thất bại, exit3, 0 lượt đo. Kernel báo failed to allocate IOVA -12, dma map 3085697024 fail. Raw evidence ở `results/experiment_w8a8_g128_20261209/board_init_failed/`. Không chạy lại conversion hoặc nhận G128 đã benchmark.

Người dùng đã bỏ W4A16 khỏi phạm vi M2, cho phép định dạng khác, không sửa driver. Quyết định hiện hành: `docs/m2_scope_decision_20261209.md`; kế tiếp thử G256 trên nhánh riêng. Nội dung dưới là checkpoint lịch sử, không còn là hướng dẫn bước tiếp mới nhất.

## Cập nhật hoàn tất conversion

Đã kiểm tra job kết thúc COMPLETED, child exit0. Conversion receipt, manifest và raw log được lưu tại `results/experiment_w8a8_g128_20261209/converted/`. Không chạy lại conversion; bước tiếp theo là hash/transfer artifact, deploy và benchmark G128 trên board. Chưa có kết quả inference G128, chưa được kết luận hiệu năng hoặc chất lượng. Không tạo swap tạm trong attempt này; chỉ dùng swap mặc định WSL. Các dòng RUNNING bên dưới là lịch sử checkpoint lúc job bắt đầu.

Automation `b44da5c5-551a-4ce6-b7f9-6e62ffce54ca`, lượt01:10 UTC. Không chạy lại baseline đã hoàn tất. Main vẫn8958c37; report14 slides ở PR#5, nhánh feat/report-measured-m1-m2.

## Đã thực hiện

- Worktree riêng `C:\Users\ADMIN\.codex\worktrees\slm-w8a8-g128\edge-slm-research`, nhánh `feat/experiment-w8a8-g128`, đã attach chat.
- Wrapper chuyển đổi có `--dtype w8a8|w8a8_g128`; helper command giữ nguyên mọi tham số ngoài dtype, hybrid_rate0/context2048, pin source/calibration/version và resource guard. Tests kiểm thay đổi đúng một biến và chặn W4A16; suite22 tests đạt.
- Commit `ceda173` đã push. Source model vẫn revision aa8e72537993ba99e69dfaafa59ed015b17504d1; không đổi calibration.
- Đã kiểm tra host/board không có thí nghiệm trùng. Board MemAvailable khoảng6.5 GiB, dịch vụ chat cũ vẫn dừng. Quota ordinaryUsageAllowed=true; không dùng reset credits.
- Conversion đã khởi chạy trong WSL, env `/home/qnhat/.local/share/slm-edge-runs/20261209/rkllm-env`, output riêng `/home/qnhat/.local/share/slm-edge-runs/20261209/pinned_w8a8_g128_3b`. `run_receipt.json` RUNNING và native log xác nhận toolkit1.3.1, CPU tự đổi float16 sangfloat32. Dùng swap mặc định WSL4 GiB với emergency guard, chưa tạo swap tạm mới.

## Job đang hoạt động — không khởi chạy lại

Host exec session `86936` ở lượt này, nhưng session ID không phải nguồn trạng thái duy nhất. Luôn đọc actual process, `run_receipt.json`, `conversion.txt` và artifact manifest trong output directory. Job có thể hoàn tất khi chat không chạy. Source hashes được verify trước khi child khởi chạy. Kết quả đo chưa có; chưa công bố artifact thành công.

## Bước tiếp theo

1. Thu trạng thái conversion. Nếu guard dừng, giữ raw evidence và kiểm RAM/swap thực; chỉ bổ sung swap tạm scoped nếu cần, cleanup sau job. Không restart WSL hay đổi cấu hình board.
2. Khi COMPLETED, hash artifact cuối từ manifest, copy sang board ở tên riêng `pinned-w8a8-g128-3b.rkllm`; không sửa normal W8A8. Lưu conversion receipt/raw log/env trong `results/experiment_w8a8_g128_20261209/`; giữ bytes raw bằng .gitattributes phù hợp.
3. Dùng binary token-event benchmark đã compile và prompt256 IDs cũ trên board, wrapper NPU driver-aware mới từ main. Bản script đã upload trước có thể còn validator renderD129 cũ: upload lại `benchmarks/run_npu_token_benchmark.py` trước khi đo. Output mới `/home/orangepi/slm_codex_runs/20261209/npu_g128_v1`, lock `/tmp/slm-research-benchmark.lock`, đủ1 warm-up +5 measured128 token.
4. NPU summary output phải là `results/experiment_w8a8_g128_20261209/npu_summary.json`, không ghi đè baseline normal W8A8. Xác nhận actual native model_dtype W8A8_G128 trong runtime log. So với W8A8 baseline bằng cùng intertoken metric, RAM và nhiệt; ghi rõ thứ tự chạy không random và chưa chấm chất lượng.
5. Commit/push nhánh experiment; cập nhật báo cáo/slides trên nhánh báo cáo riêng theo skill visual-first-slide-design rồi render/inspect. Không nhận G128 là W4A16 hoặc thay tiêu chí nghiệm thu. Sau một thí nghiệm có kết luận và báo cáo đã push, tự kết thúc lịch theo stop condition; heartbeat khi chỉ đang chạy khỏe phải DONT_NOTIFY.
