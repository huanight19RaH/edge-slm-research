# Milestone 1: ngân sách RAM, ZRAM và baseline CPU

## Phạm vi hiện hành

Đề cương Google ghi Qwen2.5-3B-Instruct **hoặc** Llama3.2-3B-Instruct. Nhóm đã khóa Qwen revision aa8e72537993ba99e69dfaafa59ed015b17504d1; không bắt buộc làm cả hai model. M1 cần hai GGUF Q4_K_M/Q8_0, ngân sách weights + KV + OS/runtime và số đo CPU8lõi. Chất lượng60câu/context sweep thuộcM3.

## Ngưỡng và đại lượng

- Trần đề cương:6500000000bytes=6.5GB SI=6.053596735GiB. Các runner resident CPU/NPU hiện dùng đúng trần này cho heuristic hệ thống MemTotal−MemAvailable, không phải riêng RSS.
- MemTotal thực8314740736bytes, cần phân biệt RAM lắp đặt, RAM Linux thấy và MemAvailable.
- RSS, file artifact và systemused là ba đại lượng khác nhau. Không cộng RSS vào systemused. ZRAMdisksize không được cộng thành RAM vật lý.
- KV theo configQwen/FP16:2×36layers×2KVheads×128dim×2bytes=36864bytes/token;512tokens18MiB. Đây là lượng payload lý thuyết; runtime/alignment và cache type phải kiểm qua log.
- OS0.55GiB và runtime0.45GiB trong workbook ban đầu là giả định, không dùng để nhận an toàn cho context chưa đo. Mô hình hiệu chỉnh phải ghi riêng OS trước nạp, RSS và PeakSystem; residual fit từ thực nghiệm không phải runtime được cô lập.

## ZRAM đang có trên board

ZRAM0 lzo-rle,disksize4157370368bytes,priority5, có dữ liệu swap đang sử dụng. Kernel liệt kê lzo/lzo-rle/zstd, không cólz4 trong snapshot. Yêu cầu đề cương là cóZRAM, không bắtbuộcLZ4/priority100. Giữ nguyên cấu hình thực đã hoạt động, ghi số liệu và tách logicalswap khỏi physicalcompressedRAM. ZRAM1 là thiết bị khác, không được tính là swap nếu chưa có mountpoint[SWAP].

Chỉ đọc để kiểm tra:
```bash
free -b
zramctl --bytes
cat /proc/swaps
cat /sys/block/zram0/mm_stat
```
Không swapoff/reset ZRAM đang chứa dữ liệu để ép khớp hướng dẫn cũ.

## Baseline CPU

Hai GGUF đã tạo từ cùng nguồn kiểm chứng, hash sau transfer. BaselineT2/TB1 cũ hợp lệ cho cấu hình đó nhưng chưa đủ yêu cầu8lõi. Hai warmupT4 trước chạmguard80C, không tính thành baseline.

Nhánhfeat/m1-completion đang kiểm chứngT8/TB8,strictpin0-7,poll0,max1.2GHz/cụm để phù hợp tản nhiệt. Lưu source/hash, lệnh, frequencybefore/applied/restored, affinity/cputime từngthread vàclock. MỗiGGUF cần1warmup+5lượt,input256/output128/context512,guard80C/6.5GB SI. Không gọi đây là8lõi ởxungtốiđa mặc định. Xem m1_completion_checkpoint.md để biết trạng thái thực.

## Đóng M1

Chỉ đóng sau đủ số đo haiGGUF, xác minh8lõi thamgia,khôngvượtguard,hoànnguyênfrequency và đốichiếu dựtoánthựctế. Log/kernel evidence phải phân biệt OOM thật, guard chủđộng vàSIGKILL khôngrõnguyênnhân. Workbook hiệu chỉnh phải tách số đo512 khỏi dựbáocontextdài chưa kiểm nghiệm.
