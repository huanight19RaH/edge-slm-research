# Phiên thực nghiệm sau khi tiếp quản board — 09/12/2026

> Cập nhật phạm vi 09/12: người dùng đã bỏ W4A16, cho phép định dạng khác và giữ nguyên driver. Xem [quyết định hiện hành](m2_scope_decision_20261209.md). Các nhận định W4A16 còn là blocker bên dưới là lịch sử trước quyết định; G128 hiện init lỗi IOVA, G256 là ứng viên tiếp theo.

## Trạng thái cuối của lượt thực nghiệm

CPU đã hoàn tất 1 warm-up + 5 lượt/config Q4_K_M và Q8_0, raw logs và summary đã push. NPU conversion đã COMPLETED; swap dự phòng WSL đã swapoff và xóa. NPU board v2 hoàn tất 1+5 lượt, child exit0, đủ 256/128 tokens; lỗi validator hardcode renderD129 được đối chiếu sysfs: observed card1 và renderD129 cùng driver RKNPU/fdab0000.npu. Original configuration được giữ nguyên; device_adjudication kiểm lại toàn bộ tiêu chí và source hashes, summary COMPLETED. Không còn process thí nghiệm CPU/NPU đang chạy tại thời điểm kết thúc lượt. Service edge-slm-chat vẫn inactive theo yêu cầu, không bị disable. Không chạy lại các job đã xong; đọc summaries trước khi lập thí nghiệm mới. Báo cáo/slides mới ở nhánh feat/report-measured-m1-m2. Các mục "đang chạy" bên dưới là checkpoint lịch sử của lượt này, không phải trạng thái hiện tại.

Người dùng xác nhận đã tắt Antigravity và yêu cầu dừng workload còn sót để làm nhiệm vụ. Đã xác định PID 1868 thuộc `edge-slm-chat.service` (user qnhat), dừng đúng service bằng systemctl stop, xác minh inactive/MainPID=0. Không disable service. MemAvailable từ khoảng 2.9 lên 6.16 GiB. Quyền mới thay thế yêu cầu chờ Antigravity trước đó cho workload đã xác định này.

## Source và runtime

- Host tải lại `Qwen/Qwen2.5-3B-Instruct@aa8e72537993ba99e69dfaafa59ed015b17504d1`. Cả 10 tệp, gồm hai safetensors shard, đã hash thực tế khớp manifest P0. Receipt: `results/board_baseline_20261209/hf_verified.json`.
- Clone và build `llama.cpp b12776/e38ea719bd29defbd8e5d11b5e1d799572cea45a` trên ARM64, thư mục riêng `/home/orangepi/slm_codex_runs/20261209/llama.cpp`. Bản server đã chạy đúng version; script build kết thúc exit 1 chỉ do CR ở tham số cuối `--version`, sau khi cả server và CLI đã build xong. Đã gọi lại `--version` trực tiếp và xác nhận đúng. Không thay runtime cũ của nhóm.
- GGUF tạo lại trên host từ source đã xác minh, chuyển sang board và kiểm tra hash. File nhỏ hơn manifest của Phúc 672 bytes; metadata GGUF phụ thuộc tên thư mục convert. Không khẳng định byte-identical với artifact Phúc; dùng manifest mới riêng có source pin và hashes thực đo.
- Hai GGUF cũ ở `/home/qnhat/llm-orangepi/models` không khớp manifest Phúc; chỉ audit metadata/hash, chưa dùng làm baseline chính thức. Các kết quả M1–M4 cũ ở dự án đó không thay thế các lượt chạy mới.

## CPU đang / đã chạy — đọc trạng thái thực trước khi chạy lại

Worktree `C:\Users\ADMIN\.codex\worktrees\slm-board-baseline\edge-slm-research`, nhánh `feat/pipeline-board-baseline`.

- Script `/home/orangepi/slm_codex_runs/20261209/streaming_cpu_baseline.py` giữ flock `/tmp/slm-research-benchmark.lock`, chỉ dừng server do chính nó tạo.
- Output `cpu_baseline_v1`: decode 4 / prefill 4 threads, warm-up bị dừng khi nhiệt độ chạm 80.384°C. Có raw stream và telemetry, không có baseline hợp lệ.
- Output `cpu_baseline_v2`: decode 4 / prefill 2 threads, warm-up bị dừng ở 80.384°C sau 54 token sinh. Không có baseline hợp lệ. Guard được sửa để kill đúng child server thay vì đợi graceful shutdown khi stream còn hoạt động.
- Output `cpu_baseline_v3`: decode 2 / prefill 1 threads, ctx512, batch256/ubatch128, 256 input tokens gồm ChatML, 128 output tokens cố định, greedy, ignore EOS cho phép đo hiệu năng. Model resident; `cache_prompt=false`, runtime báo cache_n=0. Một warm-up + 5 lượt/config Q4 rồi Q8. TTFT đo từ request loopback HTTP tới event có token ID, tách khỏi first-visible-text và prefill_ms.
- Các dòng hoàn thành được checkpoint ngay trong `<quant>/results.json`, raw SSE trong `events-*.jsonl`, samples RAM/nhiệt trong `telemetry-*.json`. Không coi run chưa đủ 5 lượt là baseline hoàn tất. Các thư mục v1/v2 giữ nguyên làm bằng chứng thất bại có kiểm soát.
- Kernel thermal trips trực tiếp: passive 75°C và 85°C, critical 115°C. Guard 80°C là ngưỡng thí nghiệm đã chọn, không phải giới hạn tuyệt đối phần cứng. T2/TB1 đã quan sát nhiệt đỉnh dưới 75°C ở các lượt đầu.
- `resident_memory_probe.json`: smaps snapshot Q4 có Pss_Anon khoảng 1.89 GiB, Pss_File khoảng 1.79 GiB. Đây là snapshot, không phải Peak. Chưa quy toàn bộ phần anonymous cho một cơ chế cụ thể. GGML_CPU_KLEIDIAI=OFF, GGML_NATIVE=ON.

## NPU chuyển đổi song song trên host WSL

Worktree riêng `C:\Users\ADMIN\.codex\worktrees\slm-npu-conversion\edge-slm-research`, nhánh `feat/pipeline-pinned-npu-conversion`.

- WSL env `/home/qnhat/.local/share/slm-edge-runs/20261209/rkllm-env`: Python 3.12.16, actual RKLLM Toolkit 1.3.1, torch2.6.0+cpu, torchvision0.21.0+cpu. AutoGPTQ được build không có CUDA extension để cài được phụ thuộc trên CPU. Không dùng CUDA path với torch2.6/RTX5070Ti nếu chưa kiểm chứng tương thích.
- `run_pinned_rkllm_conversion.py`: kiểm source hashes, calibration hash, toolkit version; lưu raw conversion.txt và receipt tài nguyên. Toolkit thông báo CPU không hỗ trợ load float16, tự đổi float32.
- Attempt đầu `pinned_w8a8_3b_guard_stopped`: RSS tới khoảng 14.38 GiB, available <1 GiB nên guard dừng. Thư mục ban đầu bị CR cuối tên do PowerShell pipe bash; đã đổi đúng tên scoped, không xóa bằng chứng.
- Attempt tiếp `pinned_w8a8_3b_swap`: đã cấp swap file riêng 16 GiB trên WSL (không phải Orange Pi), cho phép tiếp tục với emergency guard. Đang tối ưu/calibrate 36 lớp, khoảng 35 giây/lớp ở các lớp đầu. Không khởi chạy thêm conversion cùng lúc; đọc `run_receipt.json`, process và `conversion.txt` trước.
- Swap tạm `/home/qnhat/.local/share/slm-edge-runs/20261209/conversion.swap` cần `swapoff` sau khi conversion kết thúc và đủ RAM headroom; chỉ xóa đúng file này sau khi đã xác minh không còn active trong `/proc/swaps`. Không thay `.wslconfig` hay restart toàn WSL.
- NPU C++ callback runner và Python guard đã chuẩn bị ở nhánh NPU; chưa compile/chạy trên ARM khi CPU baseline đang giữ thiết bị. Sau CPU xong mới compile, chuyển artifact W8A8, hash, chạy đúng prompt token IDs và 1+5 lượt. Không coi chuyển đổi thành công là board inference thành công.

## Bước tiếp theo

1. Theo dõi tiến trình đang chạy và khóa; không chạy lại song song. Thu đủ CPU logs, kiểm 5 run thành công/config, summarize JSON/CSV bằng `summarize_streaming_baseline.py`.
2. Thu raw guard-failed attempts, runtime/build receipts, memory attribution và đối chiếu assumptions; giữ rõ RSS, system memory heuristic và file size là các đại lượng khác nhau.
3. Khi conversion host hoàn tất, thu receipt/hash/log; chuyển model W8A8 sang board và chạy NPU tuần tự. W4A16 vẫn unsupported trên RK3588/SDK1.3.1.
4. Cập nhật báo cáo/slides theo số đo thật, render bằng PowerPoint, kiểm hình, kiểm thử rồi push các nhánh riêng. Lịch heartbeat hiện tại đã được cập nhật quyền tiếp quản; tự dừng khi phần khả thi đã có bằng chứng và blocker còn lại được báo rõ.
