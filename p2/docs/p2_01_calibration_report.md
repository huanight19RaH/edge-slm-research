# P2-01: Bộ Dữ liệu Hiệu chuẩn (Calibration Dataset) cho RKLLM

- **Mã Task:** `P2-01` (`Phase 2 · NPU & Quantization`)
- **Phụ trách chính:** Phúc
- **Phối hợp:** Hưng
- **Sản phẩm chính:**
  - Dataset: [`p2/datasets/calibration_p2_v1.json`](../datasets/calibration_p2_v1.json) (`64` mẫu, `48,497` bytes)
  - Manifest: [`p2/results/p2_01_calibration_manifest.json`](../results/p2_01_calibration_manifest.json)
  - Script tái lập: [`p2/quantization/build_p2_01_calibration.py`](../quantization/build_p2_01_calibration.py)

---

## 1. Mục tiêu và Mở rộng so với Pilot 24 mẫu

Trong giai đoạn đầu M2, [`datasets/calibration_pilot_v1.json`](../../datasets/calibration_pilot_v1.json) cung cấp **24 mẫu ngắn** (`90–124` input tokens, `12–18` target tokens với cùng một câu trả lời khuôn mẫu), được đánh dấu trạng thái `PILOT_READY_NOT_QUALITY_VALIDATED`.

Nhằm phục vụ hiệu chuẩn đa dạng hơn cho các vòng lượng tử hóa và đánh giá chất lượng tiếp theo, `P2-01` mở rộng lên **`64` mẫu tự biên soạn hoàn toàn (CC0-1.0)** với:
- **Song ngữ cân bằng:** `32` mẫu tiếng Việt (`vi`) + `32` mẫu tiếng Anh (`en`).
- **4 nhóm tác vụ (`16` mẫu/nhóm):**
  1. `reasoning_analysis`: suy luận toán kỹ thuật, quy đổi GiB/GB, KV Cache, nhiệt động, thông lượng (`8 vi + 8 en`).
  2. `technical_qa`: hỏi đáp khái niệm kỹ thuật biên, bộ nhớ Linux, đo lường, phần mềm, bảo mật (`8 vi + 8 en`).
  3. `summarization`: tóm tắt văn bản ngắn và trung bình-dài đa đoạn (`8 vi + 8 en`).
  4. `structured_instruction`: tuân thủ định dạng chặt (JSON, YAML, CSV, bảng Markdown, checklist đánh số/gạch đầu dòng) (`8 vi + 8 en`).
- **16 lĩnh vực khác nhau:** `embedded_systems`, `linux_memory`, `storage_backup`, `energy_efficiency`, `smart_agriculture`, `urban_transport`, `network_protocols`, `thermodynamics`, `metrology`, `edge_deployment`, `project_planning`, `manufacturing_qa`, `software_engineering`, `data_privacy`, `water_telemetry`, `environmental_monitoring`.
- **Target đa dạng theo từng bài:** Thay câu mẫu lặp lại bằng câu trả lời mục tiêu đúng cấu trúc của từng prompt (`27–123` target tokens).

---

## 2. Cấu hình Tokenizer & Thống kê Token

| Hạng mục | Giá trị đã khóa |
| :--- | :--- |
| **Model & Revision** | `Qwen/Qwen2.5-3B-Instruct` @ `aa8e72537993ba99e69dfaafa59ed015b17504d1` |
| **Tokenizer** | `Qwen2Tokenizer` (`vocab_size=151643`, `eos_token="<|im_end|>"` / `151645`, `pad_token="<|endoftext|>"` / `151643`) |
| **Chat Template SHA256** | `cd8e9439f0570856fd70470bf8889ebd8b5d1107207f67a5efb46e342330527f` |
| **Định dạng RKLLM** | JSON list `[{'input': ..., 'target': ...}]` (`add_generation_prompt=True`, theo RKLLM SDK v1.3.1 tr. 19–20) |
| **Input tokens (`min / median / mean / max / total`)** | `45` / `86.0` / `102.97` / `319` / `6,590` |
| **Target tokens (`min / median / mean / max / total`)** | `27` / `62.0` / `65.0` / `123` / `4,160` |
| **Dataset SHA256** | `0739fbdbb57f9b61f383abc8f5bb919a7b919aad0ce280a2d6245f4c2b5db9df` |

Toàn bộ `6` tệp tokenizer/config (`config.json`, `generation_config.json`, `tokenizer.json`, `tokenizer_config.json`, `vocab.json`, `merges.txt`) được đối chiếu khớp `bytes` và `SHA256` với [`setup/quantization/model_manifest.json`](../../setup/quantization/model_manifest.json).

---

## 3. Kiểm chứng Tách biệt khỏi 60 Câu Đánh giá (Anti-Leakage Audit)

Script [`build_p2_01_calibration.py`](../quantization/build_p2_01_calibration.py) kiểm tra chéo toàn bộ `64` cặp `(prompt, target)` với **cả hai** bộ 60 câu hỏi đánh giá:
1. [`datasets/evaluation_dataset.jsonl`](../../datasets/evaluation_dataset.jsonl) (`60` câu, SHA256 `ff0328f5fa38f37a3dc806e53dc7dacdfabf1cecdd87306fd5bb08685525be2c`)
2. [`datasets/evaluation_dataset_en.jsonl`](../../datasets/evaluation_dataset_en.jsonl) (`60` câu, SHA256 `e1601c5ca55164f78fd4a950349bb89a8dfd82824ff853567c36000bfd5041c0`)

Kết quả audit (`evaluation_disjointness_audit.status = "PASSED_ZERO_NGRAM_OVERLAP"`):
- Trùng khớp văn bản trực tiếp: **`0`**
- Trùng chuỗi **`6`-word** liên tiếp (trên cả `prompt` và `reference_answer`): **`0`**
- Trùng chuỗi **`10`-word** liên tiếp (trên cả `prompt` và `reference_answer`): **`0`**
- Nguồn dữ liệu: 100% văn bản tự biên soạn (`CC0-1.0`), không lấy bất kỳ mẫu nào từ `openai/gsm8k`, `allenai/ai2_arc`, `CohereLabs/Global-MMLU`, `google/xquad`, `truthfulqa/truthful_qa`, `EdinburghNLP/xsum`, hay `google/IFEval`.

---

## 4. Lệnh Tái lập

```bash
.venv_rkllm/bin/python p2/quantization/build_p2_01_calibration.py \
  --tokenizer-dir ../results/p0_04_hf_check
```
