# P2-03: Lượng tử hóa RKLLM v1.3.1 cho RK3588S & Bằng chứng Blocker `W4A16`

- **Mã Task:** `P2-03` (`Phase 2 · NPU & Quantization`)
- **Phụ trách chính:** Phúc
- **Phối hợp:** Nhật
- **Model gốc đã khóa:** `Qwen/Qwen2.5-3B-Instruct` @ `aa8e72537993ba99e69dfaafa59ed015b17504d1`
- **Toolchain đã khóa:** `rkllm-toolkit==1.3.1` (`release-v1.3.1`, Python `3.12`, Linux `x86_64`) trên `target_platform="rk3588"` (Orange Pi 5 / RK3588S)
- **Tệp sản phẩm chính:**
  - Script & cấu hình: [`p2/quantization/run_p2_03_rkllm.py`](../quantization/run_p2_03_rkllm.py), [`p2/quantization/p2_03_calibration_config.json`](../quantization/p2_03_calibration_config.json)
  - Manifest tổng hợp 3B: [`p2/results/p2_03_rkllm_3b_manifest.json`](../results/p2_03_rkllm_3b_manifest.json)
  - Checksums: [`p2/results/checksums.sha256`](../results/checksums.sha256)
  - Bằng chứng Blocker `W4A16`: [`p2/results/p2_03_w4a16_blocker.json`](../results/p2_03_w4a16_blocker.json) & [`p2/results/p2_03_w4a16_guardrail.txt`](../results/p2_03_w4a16_guardrail.txt)

---

## 1. Bằng chứng Blocker đối với `W4A16` trên RK3588S

Đề cương gốc dự kiến thử hai định dạng NPU là **`W8A8`** và **`W4A16`**. Tuy nhiên:
1. Theo tài liệu chính thức `Rockchip_RKLLM_SDK_EN_1.3.1.pdf` (trang 19), `target_platform="rk3588"` **chỉ hỗ trợ** 4 định dạng: `w8a8`, `w8a8_g128`, `w8a8_g256`, `w8a8_g512`. Các định dạng `w4a16` và `w4a16_g*` chỉ hỗ trợ trên **RK3576 / RV1126B / RK3562**.
2. Kiểm chứng thực thi trực tiếp guardrail tại [`setup/quantization/convert_rkllm.py`](../../setup/quantization/convert_rkllm.py) với `--platform rk3588 --dtype w4a16` trả về **`exit_code = 3`**:
   ```text
   [BLOCKER] quantized_dtype='w4a16' is NOT supported on target_platform='rk3588' in RKLLM SDK v1.3.1! Supported dtypes for rk3588: ['w8a8', 'w8a8_g128', 'w8a8_g256', 'w8a8_g512']
   ```
   Log gốc được lưu tại [`p2/results/p2_03_w4a16_guardrail.txt`](../results/p2_03_w4a16_guardrail.txt).
3. Theo quyết định phạm vi M2 đã được duyệt tại [`docs/m2_scope_decision_20261209.md`](../../docs/m2_scope_decision_20261209.md), `W4A16` được loại khỏi danh sách bắt buộc (không sửa driver nhân, không đánh đồng grouped `w8a8_g*` với 4-bit) và thay thế bằng các biến thể 8-bit được SDK `v1.3.1` hỗ trợ trên RK3588S.

---

## 2. Kết quả Chuyển đổi & Đối chiếu Artifact `Qwen2.5-3B-Instruct`

Tất cả 3 lần chuyển đổi `Qwen/Qwen2.5-3B-Instruct` (`aa8e725`) trên Linux `x86_64` sử dụng cùng tham số khóa: `platform=rk3588`, `algorithm=normal`, `optimization_level=0`, `num_npu_core=3`, `max_context=2048`, `hybrid_rate=0.0`, `device=cpu`, calibration [`datasets/calibration_pilot_v1.json`](../../datasets/calibration_pilot_v1.json) (`SHA256: 6b65ae14...`), toolkit thực tế `1.3.1` (`torch 2.6.0+cpu`).

| `quantized_dtype` | Dung lượng (`bytes`) | `GiB` / `GB` (SI) | SHA256 | Thời gian convert & Peak Host RSS | Trạng thái trên Orange Pi 5 (`driver 0.9.8`) |
| :--- | :---: | :---: | :--- | :---: | :--- |
| **`w8a8`** | `3,749,534,180` | `3.4920 GiB` / `3.7495 GB` | `38fda31f5fa384dfc7abd4ba22b0711473b282693a8ab652e10c7bb4a03cb057` | `1361.7 s` · `14.514 GiB` RSS (`2.820 GiB` swap) | **Đạt (1 warm-up + 5 lượt):** TTFT median `1.6987 s`, decode `6.9691 tok/s`, Peak RSS `3.1026 GiB`, Peak Sys `4.3888 GiB` |
| **`w8a8_g256`** | `3,922,047,132` | `3.6527 GiB` / `3.9220 GB` | `a50ef33529e21aa96a2ab1d0d575d4fe70a1753467024170c19a5e00074caf7e` | `1299.7 s` · `14.676 GiB` RSS (`3.351 GiB` swap) | **Đạt (1 warm-up + 5 lượt):** TTFT median `3.2437 s`, decode `4.4826 tok/s`, Peak RSS `3.3351 GiB`, Peak Sys `4.6056 GiB` |
| **`w8a8_g128`** | `4,097,558,620` | `3.8161 GiB` / `4.0976 GB` | `dfb936b04bfd15c8ddcdb8beb7b18da4d324f6dafaac4cebb4b1cf75753d5320` | `1300.8 s` · `14.679 GiB` RSS (`3.999 GiB` swap) | **Lỗi `rkllm_init` (`exit 3`, 0 lượt):** kernel báo `failed to allocate IOVA: -12`, `dma map 3085697024 fail` |

> **Lưu ý về nguồn chứng cứ:** Các tệp `.rkllm` nhị phân không được lưu trong Git theo `.gitignore`. Toàn bộ receipt tài nguyên từng giây, manifest và log raw của 3 lần chuyển đổi nằm tại [`results/npu_pinned_20261209/converted/`](../../results/npu_pinned_20261209/converted/), [`results/experiment_w8a8_g256_20261209/converted/`](../../results/experiment_w8a8_g256_20261209/converted/), và [`results/experiment_w8a8_g128_20261209/converted/`](../../results/experiment_w8a8_g128_20261209/converted/).

---

## 3. Ghi chú về Dung lượng & Phục vụ Giai đoạn Tiếp theo (`M3`)

1. **Ngân sách bộ nhớ trên 8 GB RAM:** Cả `w8a8` (`3.4920 GiB`) và `w8a8_g256` (`3.6527 GiB`) đều giữ Peak System RAM ở `4.3888–4.6056 GiB` tại `context=512`, nằm dưới ngưỡng trần `6.5 GB SI` (`6.0536 GiB`).
2. **Sẵn sàng chuyển đổi với bộ calibration `P2-01` (64 mẫu):** Nếu nhóm chạy lại lượng tử hóa `3B` với bộ calibration mở rộng [`p2/datasets/calibration_p2_v1.json`](../datasets/calibration_p2_v1.json) để đánh giá tác động lên điểm chất lượng 60 câu ở Phase 3, có thể chạy trực tiếp:
   ```bash
   .venv_rkllm/bin/python p2/quantization/run_p2_03_rkllm.py \
     --check-w4a16-blocker \
     --smoke-model-dir /path/to/Qwen2.5-3B-Instruct \
     --dtypes w8a8 w8a8_g256 \
     --dataset p2/datasets/calibration_p2_v1.json \
     --reconcile
   ```
   *(Lưu ý phần cứng host: cần ít nhất ~18–20 GiB tổng RAM + swap trên máy Linux `x86_64` khi chuyển đổi model 3B do backend CPU tự nâng tensor sang `float32`).*
