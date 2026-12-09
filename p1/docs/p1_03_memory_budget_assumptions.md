# P1-03: Mô hình Ngân sách Bộ nhớ (8GB RAM) & Giả định Kỹ thuật

> Bản dưới là dự toán ban đầu. Hiệu chỉnh09/12 dùng sốđoCPU8 và workbooklive tại [empirical_memory_budget.xlsx](../../results/m1_completion_20261209/empirical_memory_budget.xlsx), [giải thíchnghiệmthu](../../docs/m1_m2_technical_acceptance_20261209.md). Không dùng nhậnđịnh antoàncontextdài bên dưới thay kiểmnghiệmM3.

- **Phụ trách chính:** Phúc (`P1-03`)
- **Phối hợp:** Nhật (`P1-02`, `P1-04`), Hưng (`P1-06`)
- **Workbook & Dữ liệu kèm theo:**
  - [`results/p1_03_memory_budget.xlsx`](../results/p1_03_memory_budget.xlsx)
  - [`results/p1_03_memory_budget.csv`](../results/p1_03_memory_budget.csv)
  - [`results/p1_03_memory_budget.json`](../results/p1_03_memory_budget.json)
  - Script tái lập: [`quantization/build_p1_03_memory_budget.py`](../quantization/build_p1_03_memory_budget.py)

---

## 1. Chuẩn hóa đơn vị (`GiB` vs `GB`) & Trần an toàn đề cương

Do Linux (`free -b`, `/proc/meminfo`) và công cụ runtime báo cáo theo hệ nhị phân (**GiB**, $1\text{ GiB} = 2^{30} = 1{,}073{,}741{,}824\text{ bytes}$), trong khi đề cương ghi ngưỡng **6.5 GB / 6.8 GB**, mô hình thống nhất dùng **`GiB`** làm đơn vị chuẩn nội bộ và quy đổi song song sang **`GB` (SI, $10^9$ bytes)** để tránh sai số ~7.37% giữa hai hệ:

| Ngưỡng tham chiếu | Giá trị theo GiB (IEC) | Giá trị theo GB (SI) | Ý nghĩa vận hành trên 8 GiB RAM |
| :--- | :---: | :---: | :--- |
| **RAM vật lý Orange Pi 5** | `8.0000 GiB` | `8.5899 GB` | 8GB LPDDR4X trên bo mạch |
| **Usable RAM (giả định)** | `7.6000 GiB` | `8.1604 GB` | Sau phần cứng/CMA/reserved *(chờ Nhật đo `free -b` ở `P1-02`)* |
| **Trần nghiêm ngặt 6.5 GB (SI)** | `6.0536 GiB` | `6.5000 GB` | Chừa ~`1.55 GiB` dự phòng trước khi chạm `7.60 GiB` |
| **Trần mở rộng 6.8 GB (SI)** | `6.3330 GiB` | `6.8000 GB` | Chừa ~`1.27 GiB` dự phòng |
| **Trần 6.5 GiB (IEC)** | `6.5000 GiB` | `6.9793 GB` | Chừa ~`1.10 GiB` dự phòng |

---

## 2. Trọng số GGUF thực đo từ `P1-01` (`Qwen/Qwen2.5-3B-Instruct`)

Nguồn model: `Qwen/Qwen2.5-3B-Instruct` @ revision `aa8e72537993ba99e69dfaafa59ed015b17504d1`, convert bằng `llama.cpp` release **`b12776`** (xem [`results/p1_01_gguf_3b_manifest.json`](../results/p1_01_gguf_3b_manifest.json)):

| Biến thể GGUF | Kích thước (bytes) | Dung lượng (`GiB`) | Dung lượng (`GB` SI) | SHA256 (8 ký tự đầu) |
| :--- | :---: | :---: | :---: | :---: |
| `F16` (tham chiếu trung gian) | `6,178,317,504` | `5.7540 GiB` | `6.1783 GB` | `23d4a094` |
| **`Q8_0`** | `3,285,476,544` | **`3.0598 GiB`** | `3.2855 GB` | `49306458` |
| **`Q4_K_M`** | `1,929,903,296` | **`1.7974 GiB`** | `1.9299 GB` | `a88e841c` |

---

## 3. Công thức KV Cache & Chi tiết thông số kiến trúc

Từ `config.json` của `Qwen2.5-3B-Instruct` (`Qwen2ForCausalLM`, GQA 16 Query heads / 2 KV heads):
- `num_hidden_layers` ($L$) = `36`
- `num_key_value_heads` ($n_{\text{kv}}$) = `2`
- `head_dim` ($d_{\text{head}}$) = `128`

$$\text{KV Cache (bytes)} = 2 \times L \times n_{\text{kv}} \times d_{\text{head}} \times b_{\text{kv}} \times C$$

- Với **KV Cache `FP16`** ($b_{\text{kv}} = 2\text{ bytes}$): $2 \times 36 \times 2 \times 128 \times 2 = 36{,}864\text{ bytes/token} = \mathbf{36\text{ KiB/token}}$ (`0.0703 GiB` @ 2048 tokens; `0.1406 GiB` @ 4096 tokens).
- Với **KV Cache `Q8_0`** ($b_{\text{kv}} = 1\text{ byte}$, tùy chọn tham khảo cho P3/P4): $18{,}432\text{ bytes/token} = \mathbf{18\text{ KiB/token}}$.

---

## 4. Giả định hệ thống (chờ hiệu chỉnh thực nghiệm `P1-02` / `P1-04` / `P1-06`)

1. **OS Idle Headless (`os_idle_gib = 0.55 GiB`):** Ước lượng RAM nền Armbian/Ubuntu Server không chạy desktop GUI. Cần Nhật cập nhật số đo `MemTotal - MemAvailable` lúc nhàn rỗi ở `P1-02`.
2. **Runtime + Compute Scratch (`runtime_overhead_gib = 0.45 GiB`):** Ước lượng cho binary `llama.cpp`, `ggml` compute buffer, và trang nhớ đệm của quá trình nạp model. Cần hiệu chỉnh theo Peak RSS thực tế ở `P1-04` và `P1-06` (lưu ý nếu bật `mmap`, trang nhớ file có thể nằm trong Page Cache và bị Linux thu hồi khi áp lực RAM cao, khác với `--no-mmap` giữ toàn bộ trong Anonymous RSS).
3. **ZRAM:** Không tính ZRAM vào phần cộng dung lượng lý thuyết để giữ kịch bản an toàn không swap; khi đối chiếu ở `P1-06` cần tách riêng `Peak RSS` với `ZRAM used`.

---

## 5. Tóm tắt Dự toán Ngân sách Bộ nhớ (KV Cache `FP16`)

| Cấu hình Weights | Context | Weights (`GiB`) | KV Cache (`GiB`) | OS + Runtime (`GiB`) | Tổng (`GiB`) | Tổng (`GB` SI) | Dư vs `7.6 GiB` | Đánh giá vs `6.5 GB` (`6.0536 GiB`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`Q4_K_M`** | `512` | `1.7974` | `0.0176` | `1.0000` | `2.8149` | `3.0225` | `+4.7851` | **PASS** |
| **`Q4_K_M`** | `1024` | `1.7974` | `0.0352` | `1.0000` | `2.8325` | `3.0414` | `+4.7675` | **PASS** |
| **`Q4_K_M`** | `2048` | `1.7974` | `0.0703` | `1.0000` | `2.8677` | `3.0791` | `+4.7323` | **PASS** |
| **`Q4_K_M`** | `4096` | `1.7974` | `0.1406` | `1.0000` | `2.9380` | `3.1546` | `+4.6620` | **PASS** |
| **`Q4_K_M`** | `8192` | `1.7974` | `0.2812` | `1.0000` | `3.0786` | `3.3056` | `+4.5214` | **PASS** |
| **`Q4_K_M`** | `16384` | `1.7974` | `0.5625` | `1.0000` | `3.3599` | `3.6076` | `+4.2401` | **PASS** |
| **`Q8_0`** | `512` | `3.0598` | `0.0176` | `1.0000` | `4.0774` | `4.3781` | `+3.5226` | **PASS** |
| **`Q8_0`** | `1024` | `3.0598` | `0.0352` | `1.0000` | `4.0950` | `4.3970` | `+3.5050` | **PASS** |
| **`Q8_0`** | `2048` | `3.0598` | `0.0703` | `1.0000` | `4.1302` | `4.4347` | `+3.4698` | **PASS** |
| **`Q8_0`** | `4096` | `3.0598` | `0.1406` | `1.0000` | `4.2005` | `4.5102` | `+3.3995` | **PASS** |
| **`Q8_0`** | `8192` | `3.0598` | `0.2812` | `1.0000` | `4.3411` | `4.6612` | `+3.2589` | **PASS** |
| **`Q8_0`** | `16384` | `3.0598` | `0.5625` | `1.0000` | `4.6223` | `4.9632` | `+2.9777` | **PASS** |

**Nhận xét cho P1-04 / P1-06:** Cả `Q4_K_M` và `Q8_0` trên `Qwen2.5-3B-Instruct` đều nằm **rất sâu dưới trần nghiêm ngặt `6.0536 GiB` (`6.5 GB` SI)** ngay cả khi mở context lên `16,384` tokens (nhờ GQA 2 KV heads chỉ tốn `36 KiB/token`). Phần còn lại cần Nhật & Hưng đo thực tế trên Orange Pi 5 để điền vào sheet **`Calibration Log`** của [`results/p1_03_memory_budget.xlsx`](../results/p1_03_memory_budget.xlsx) nhằm hiệu chỉnh phần `Runtime Scratch` và kiểm chứng sai số thực nghiệm.
