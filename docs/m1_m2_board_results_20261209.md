# Kết quả thực nghiệm 3B trên Orange Pi 5 — 09/12/2026

## Kết quả CPU đã hoàn tất

Hai bản GGUF được tạo lại từ `Qwen/Qwen2.5-3B-Instruct` tại revision `aa8e72537993ba99e69dfaafa59ed015b17504d1`. Cả 10 file nguồn, bao gồm hai shard safetensors, đã được đọc và đối chiếu SHA256 thực tế. Converter và server ARM dùng cùng llama.cpp `b12776/e38ea719bd29defbd8e5d11b5e1d799572cea45a`. Hai GGUF đã được hash lại sau transfer; không dùng các GGUF khác nguồn có sẵn trên board.

| Cấu hình CPU | n đo | TTFT median | IQR TTFT | Decode median | IQR decode | Peak RSS | Peak system used |
|---|---:|---:|---:|---:|---:|---:|---:|
| Q4_K_M | 5 | 39.066 s | 79.970 ms | 6.364 tok/s | 0.049 tok/s | 3.684 GiB | 3.496 GiB |
| Q8_0 | 5 | 22.569 s | 44.124 ms | 5.962 tok/s | 0.030 tok/s | 5.140 GiB | 4.541 GiB |

Nguồn: [JSON đầy đủ](../results/board_baseline_20261209/cpu_summary.json), [CSV](../results/board_baseline_20261209/cpu_summary.csv), các file `Q4_K_M/` và `Q8_0/` cùng thư mục chứa raw SSE, timing runtime và telemetry. Mỗi cấu hình có thêm một warm-up được lưu nhưng loại khỏi thống kê. Các giá trị đỉnh trong bảng lấy cực đại trên năm lượt đo, không phải median đỉnh.

Quan sát: Q4 giảm dung lượng tệp và RSS, decode nhanh hơn nhẹ trong phiên này; Q8 xử lý prompt nhanh hơn nên TTFT ngắn hơn. Đây là so sánh của một prompt và cấu hình cụ thể, chưa cô lập nguyên nhân kernel hay suy rộng sang các tác vụ khác. Không dùng throughput để kết luận chất lượng ngôn ngữ.

## Phương pháp và các thay đổi để chạy được trên thiết bị

- Prompt hiệu năng tiếng Anh có đúng **256 token gồm ChatML**, được tạo bằng tokenizer tại revision đã pin và kiểm tra lại với `/tokenize` của server đang đo. Token IDs và SHA256 text được lưu. Đây không phải một item của tập đánh giá chất lượng.
- Model resident trên CPU, chạy tuần tự Q4 rồi Q8; `cache_prompt=false`, các lượt đo báo `cache_n=0`. Đầu ra cố định **128 token**, greedy, repeat penalty 1.1, ignore EOS bật cho phép đo hiệu năng; context 512, batch256/ubatch128.
- TTFT bắt đầu trước request loopback và kết thúc tại event SSE đầu tiên có token ID. First-visible-text và runtime prefill timing được lưu riêng. Không tính thời gian load model vào TTFT này; chưa đo cold-start request latency.
- Cấu hình đạt: **2 threads decode / 1 thread prefill**. Hai warm-up trước đó dùng 4/4 và 4/2 threads chạm guard **80.384°C** nên dừng, không được đưa vào baseline.
- Kernel báo passive trips **75°C, 85°C**, critical **115°C**. Guard80°C là ngưỡng thí nghiệm, không phải giới hạn tuyệt đối của SoC. Lượt đạt có đỉnh Q4 **75.769°C**, Q8 **78.538°C**; có thể bị điều chỉnh tần số ở passive trip. Chưa có trace clock để định lượng throttling.
- Giữ nguyên desktop/remote services và ZRAM hiện có. Vì vậy đây là baseline của cấu hình thiết bị được ghi nhận, không phải benchmark headless chỉ còn SSH/Tailscale hoặc phép đo tối ưu hết 8 core. Các sai khác với protocol dự kiến 4 thread được báo rõ để nhóm review.
- Lấy mẫu RSS, `MemTotal - MemAvailable` và nhiệt độ mỗi khoảng 50 ms. Guard RAM **6,500,000,000 bytes = 6.0536 GiB**; không nhầm với 6.5 GiB. Polling có thể bỏ qua đỉnh rất ngắn.
- Trace swap/ZRAM bổ sung dài 280 giây ở phần cuối phiên quan sát swap used **356–400.5 MiB**, ZRAM0 physical allocated tối đa **141.871 MiB**. Đây là trace hệ thống có coverage một phần, không phải peak/causal delta toàn bộ Q4 và Q8. Có dùng swap; không kết luận phiên này là no-swap.

## Đối chiếu memory budget

Kích thước tệp tạo lại: Q4_K_M **1,929,902,624 bytes**, Q8_0 **3,285,475,872 bytes**. Chúng nhỏ hơn receipt của Phúc 672 bytes; metadata GGUF có thể phụ thuộc tên thư mục chuyển đổi. Không tuyên bố byte-identical hay xóa receipt cũ; bản mới có provenance riêng từ source hash đã kiểm tra.

Công thức cache FP16 một chuỗi vẫn là `2 × 36 × 2 × 128 × 2 = 36,864 bytes/token`: dự toán 18 MiB ở context 512, 144 MiB ở 4096. Đây là dự toán theo kiến trúc/dtype; chưa đo phân rã cache allocation trong runtime, và chưa khảo sát context sweep của milestone 3.

Giả định cũ OS 0.55 GiB + runtime 0.45 GiB chưa phải calibration thực tế của phiên này. Preflight `total - available` trước Q4 khoảng 1.60 GiB và trước Q8 khoảng 1.58 GiB. Snapshot smaps Q4 có PSS anonymous khoảng 1.89 GiB và file-backed khoảng 1.79 GiB; đây là snapshot, không phải Peak. Chưa quy toàn bộ anonymous cho repack hoặc một allocator cụ thể. CPU build có `GGML_CPU_KLEIDIAI=OFF`, `GGML_NATIVE=ON`.

Không cộng RSS vào system-used, không dùng kích thước GGUF thay RSS, không cộng ZRAM disksize vào RAM vật lý. `MemAvailable` có tính reclaimability của page cache nên `total - available` khác tổng RSS của mọi tiến trình. Cần giữ ba đại lượng riêng trong workbook và biểu đồ. Các đường Q8 cache xấp xỉ 1 byte/phần tử của workbook cũ cần tính thêm block metadata trước khi dùng làm con số chính xác.

## Pipeline NPU W8A8

Nhánh `feat/pipeline-pinned-npu-conversion` dùng cùng source revision và hashes, calibration pilot 24 mẫu VI/EN có hash đã khóa, actual toolkit 1.3.1, Python 3.12.16 và torch 2.6.0+cpu. Toolkit thông báo CPU tự đổi yêu cầu float16 sang float32.

Attempt đầu dừng có kiểm soát khi available RAM WSL xuống dưới 1 GiB. Attempt sau cho phép swap với emergency guard; đã chuyển đổi thành công. Peak RSS process chuyển đổi khoảng 14.514 GiB, tổng swap used quan sát tối đa 2.82 GiB. Swap file dự phòng 16 GiB riêng trên WSL đã được swapoff và xóa sau job; không thay ZRAM trên Orange Pi.

Artifact cuối **3,749,534,180 bytes**, SHA256 `38fda31f5fa384dfc7abd4ba22b0711473b282693a8ab652e10c7bb4a03cb057`. Kích thước file lúc export chưa đóng hoàn toàn không được dùng làm kích thước cuối. Receipt conversion và raw log nằm trong `results/npu_pinned_20261209/converted/` sau khi tích hợp nhánh NPU.

Kết quả board chỉ được công nhận sau khi wrapper xác minh hash model, chạy 256 input IDs giống CPU, callback ghi nhận đủ 128 output IDs, có performance counter phù hợp, đủ 1 warm-up + 5 lượt đạt, có bằng chứng mở thiết bị NPU và telemetry trong giới hạn. Xem `results/npu_pinned_20261209/npu_summary.json` để biết trạng thái đo cuối; conversion thành công không tự chứng minh inference thành công.

**Kết quả board đã hoàn tất:** 1 warm-up và 5 lượt đo, child exit0, đúng 256 input IDs và 128 callback IDs mỗi lượt. TTFT median **1.6987 s**, IQR **48.7956 ms**; intertoken throughput median **6.9691 tok/s**, IQR **0.02348 tok/s**; prefill median **150.765 tok/s**. Peak RSS trên các lượt đo **3.1026 GiB**, peak `total - available` **4.3888 GiB**, nhiệt độ đỉnh **66.538°C**. Nguồn: [NPU summary](../results/npu_pinned_20261209/npu_summary.json).

SDK mở `/dev/dri/card1`; sysfs xác nhận cả card1 và renderD129 cùng driver `RKNPU`, thiết bị `fdab0000.npu`. Validator ban đầu hardcode renderD129 nên receipt gốc v2 ghi INCOMPLETE dù child exit0 và đủ5 lượt đạt. [Device adjudication](../results/npu_pinned_20261209/npu_baseline_v2/device_adjudication.json) kiểm lại mọi token/perf/resource/exit criterion và hash source files, công nhận sau audit driver mapping; receipt gốc được giữ nguyên. Bản wrapper mới xác minh driver thực thay vì tên node cố định. Các hashes đã được kiểm lại từ Git blobs và checkout độc lập, không bị đổi LF/CRLF. Attempt v1 thiếu receipt kết thúc do fd-permission race không dùng cho summary.

Runtime native xác nhận RKLLM1.3.1, driver0.9.8, targetRK3588/W8A8, 3 NPU cores và helper CPU[4,5,6,7]. Khác biệt helper CPU và số luồng CPU baseline là một phần cấu hình triển khai, cần giữ rõ khi so sánh.

TTFT NPU có phạm vi `rkllm_run → callback token`, còn CPU gồm loopback HTTP; giữ rõ khác biệt wrapper. Để so thông lượng, có thêm metric chung `(128−1)/(thời điểm token cuối − token đầu)` từ events của từng backend, bên cạnh timing native. Không so hai metric khác định nghĩa như thể giống nhau.

## Trạng thái task và nghiệm thu

| Task | Phần đã làm | Phần cần giữ rõ |
|---|---|---|
| P1-01 | Source hashes thực tế, 2 GGUF tạo lại, hash sau transfer | Manifest mới riêng, không khẳng định byte-identical với file Phúc |
| P1-02 | OS/RAM/ZRAM receipt, config threads và guard | Chạy trên desktop hiện hữu; T2/TB1 là thích nghi theo nhiệt, chưa benchmark headless |
| P1-03 | Công thức FP16, workbook gốc, số đo đối chiếu | Overhead và cache quantized chưa là hằng số đã hiệu chuẩn |
| P1-04 | Hai GGUF 3B deploy và chạy ở context 512 | Chưa context sweep |
| P1-05 | 5 lượt đạt/config, warm-up riêng, TTFT token event, raw logs | Một prompt; chưa cold-start, coverage swap bổ sung một phần |
| P1-06 | Bảng kết quả, phân tích chênh lệch, biểu đồ/slides | Review sai khác với protocol; Q8 không phải chất lượng FP16 gốc |
| P2-01 | Corpus calibration pilot 24 mẫu, tokenizer pin, hash và overlap audit | Chưa chứng minh chất lượng hay độ đại diện |
| P2-02/03 | Toolkit actual version, input hashes, conversion W8A8 hoàn tất | W4A16 vẫn unsupported trên RK3588 |
| P2-04/05 | W8A8 board: warm-up + 5 lượt đạt, callback/raw evidence, child exit0, driver mapping đã audit | Không suy thành W4A16 hoặc chất lượng đã đạt |
| P2-06 | Thiết kế đối chiếu cùng token IDs | Backend + quantization cùng đổi; không tách riêng tác động NPU |

W4A16 không được hỗ trợ trên RK3588 trong [SDK 1.3.1, tr. 19–20](https://github.com/airockchip/rknn-llm/blob/release-v1.3.1/doc/Rockchip_RKLLM_SDK_EN_1.3.1.pdf). Giữ đây là blocker tiêu chí hai artifact của đề cương; grouped W8A8 chỉ là phương án nghiên cứu bổ sung, không tự thay tiêu chí nghiệm thu. Chưa chạy 60 câu chất lượng, đánh giá năng lượng hay xác lập tính mới khoa học.

## Tái lập và bàn giao

Code/raw logs được push trên các nhánh pipeline riêng, báo cáo/slides trên `feat/report-measured-m1-m2`. [Storyboard và kịch bản](../reports/board_measurements_20261209/presentation_script.md), ledger, PPTX editable, PDF và QA render đi cùng repo. Không sửa worksheet nguồn trong lần này.

Trên host có dependencies:

```powershell
python -m pytest -q
python benchmarks/summarize_streaming_baseline.py --input results/board_baseline_20261209 --out results/board_baseline_20261209/cpu_summary.json
python reports/board_measurements_20261209/build_deck.py
python reports/board_measurements_20261209/render_qa.py
```

Trước chạy lại board: kiểm process/service và lock `/tmp/slm-research-benchmark.lock`, dùng output directory mới; không chạy inference song song. Source weights và compiled model nằm ngoài Git. Service `edge-slm-chat.service` hiện được dừng theo yêu cầu người dùng; không bị disable.
