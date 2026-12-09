# Giao thức benchmark M1/M2 hiện hành — 09/12/2026

Task P0-06/P1-05/P2-05. Áp dụng cho số đo mới trong `results/m1_completion_20261209/`, `results/npu_pinned_20261209/` và `results/experiment_w8a8_g256_20261209/`. [Hồ sơ nghiệm thu](m1_m2_technical_acceptance_20261209.md) ghi trạng thái cuối.

## Đầu vào và điều khiển

- Model Qwen2.5-3B-Instruct, revision aa8e72537993ba99e69dfaafa59ed015b17504d1. Cùng source/tokenizer đã hash; GGUF và RKLLM có manifest riêng.
- Cùng 256 input IDs gồm ChatML, 128 output token; context runtime 512. Greedy, repeat penalty 1.1, ignore EOS để giữ số token hiệu năng. Chưa phải chế độ chấm chất lượng.
- Model resident. Một lượt warm-up bỏ khỏi thống kê, sau đó năm lượt đo mỗi cấu hình. Xóa lịch sử/cache prompt, kiểm token counts và raw callbacks/events.
- CPU: Q4_K_M và Q8_0, T8/TB8, strict affinity0–7, cap tối đa1.2GHz trên cả ba policy, poll0. Đối chiếu CPU time/affinity và clock; lưu cấu hình xung trước/sau, hoàn nguyên sau job. Bản T2/TB1 cũ giữ riêng.
- NPU: W8A8 và W8A8_G256, Toolkit/Runtime1.3.1, driver0.9.8,3NPUcores và helperCPU4–7. NPU chạy với chính sách xung gốc. W4A16 đã bỏ theo quyết định người dùng; G128 init lỗi, không đưa vào cấu hình thành công.
- CPU/NPU thực thi tuần tự, cùng lock `/tmp/slm-research-benchmark.lock`. Không dừng workload không xác định. Dịch vụ chat cũ giữ inactive theo yêu cầu tiếp quản; không disable.

## Metrics

| Metric | Định nghĩa |
|---|---|
| CPU TTFT | Request HTTP loopback đến event đầu có token ID |
| NPU TTFT | Lời gọi rkllm_run đến callback đầu có token ID không âm |
| Prefill | Timing native, báo riêng; không gán làm TTFT |
| Intertoken tok/s | 127 khoảng thời gian giữa 128 token, từ event đầu đến cuối |
| Native decode tok/s | Giữ riêng, không trộn với intertoken throughput |
| Peak RSS | Các trang resident của tiến trình, có thể gồm file-backed pages |
| Peak system | Heuristic MemTotal−MemAvailable; không cộng RSS vào đây |
| Swap/ZRAM | Phân biệt logical swap/data, compressed size và total physical ZRAM |

Cả hai TTFT loại trừ nạp model. Phạm vi wrapper khác nhau nên không diễn giải chênh lệch như tác động backend đã được cô lập. Báo median và IQR từ năm lượt.

## Tài nguyên và nhiệt

Trần hiện hành **6.500.000.000 bytes = 6.053596735 GiB**, áp dụng cho heuristic hệ thống. Không dùng6.5GiB làm trần mới. Warning6.0GiB chỉ là cảnh báo, không phải bằng chứng OOM.

Guard generation CPU/NPU lấy mẫu khoảng50ms, dừng khi nhiệt≥80°C hoặc vượt ngân sách. CPU kiểm RAM khi nạp; NPU có dữ liệu all-phase. PeakCPU tổng hợp hiện chỉ thuộc cửa sổ generation. Cần ghi đúng cửa sổ đo, không gọi đó là peak cả vòng đời.

CPU làm nguội dưới55°C trước mỗi lượt. NPU bắt đầu khi board rảnh và mát, thực hiện batch native1+5 liên tiếp. Hai chu kỳ nhiệt khác nhau; DVFS/nhiệt/thứ tự không random là giới hạn của đối chiếu này. Không tăng guard để nhận pass.

ZRAM hiện có lzo-rle,disksize4157370368bytes,priority5. Giữ dữ liệu đang dùng. CPU có snapshot trước/sau và swap trước nạp, chưa có trace ZRAM vật lý liên tục đủ từng lượt. Dung lượng disksize không phải RAM thêm.

## Kiểm chứng và bằng chứng

- Hash sau transfer, actual versions, binary/source receipt, prompt ID và parameter metadata.
- CPU cần đúng128 token, input256, cache_n0, raw event timings; chứng minh đủ8lõi có CPU time dương khi ghim một lõi.
- NPU cần actual driver RKNPU. card1 vàrenderD129 là alias cùngfdab0000.npu, khác displaycard0. Receipt normalW8 v2 có adjudication riêng vì validator cũ chỉ chấp nhận renderD129; giữ nguyên original receipt.
- Process exit0, đủ1+5 lượt, không lỗi guard. Không biến init failure/model nhỏ/dry-run thành số đo3B.
- SIGKILL hoặc vượt guard không tự chứng minh OOM killer. Chỉ kết luận OOM khi có kernel/cgroup evidence phù hợp.

Runner CLI/schema1.0 cũ trong P0 là hồ sơ tương thích, không phải giao thức resident này. Trường cũ `within_budget_6_5_gib` và heuristic `oom_flag` phải đọc theo giới hạn lịch sử; không dùng chúng thay raw evidence hiện hành.

## M3/M4

Khảo sát context512/1024/2048/4096 và chất lượng60câu ởM3; stress15lượt và tối ưu trải nghiệm ởM4. Đồ thị RKLLM hiện compile max-context2048, không mặc nhiên chạy được4096 chỉ bằng đổi tham số runtime. Các mức dài cần artifact/cấu hình tương thích và đo lại.
