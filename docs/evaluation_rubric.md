# Tiêu chuẩn & Thang điểm Đánh giá Chất lượng SLM Tổng quát (Evaluation Rubric)

- **Mã Task:** `P0-09`
- **Phụ trách:** Hưng (Benchmark & Evaluation Lead)
- **Domain mục tiêu:** Mô hình Ngôn ngữ Nhỏ (SLM 3B) trả lời câu hỏi tổng quát ngoại tuyến (General-Purpose Offline QA Assistant).
- **Tập dữ liệu chuẩn:**
  - Bản song ngữ mặc định (`10 VI + 50 EN`): [datasets/evaluation_dataset.jsonl](../datasets/evaluation_dataset.jsonl) (`60` mẫu = `15` mẫu x `4` nhóm, manifest [datasets/dataset_manifest.json](../datasets/dataset_manifest.json)).
  - Bản thuần Tiếng Anh (`60 EN`): [datasets/evaluation_dataset_en.jsonl](../datasets/evaluation_dataset_en.jsonl) (`60` mẫu = `15` mẫu x `4` nhóm, thay 10 mẫu Việt bằng `Global-MMLU en` và `XQuAD en`, manifest [datasets/dataset_manifest_en.json](../datasets/dataset_manifest_en.json)).

---

## 1. Cấu trúc Bộ 60 Mẫu Benchmark Tổng quát (15 x 4)

| Nhóm (`category`) | Số lượng | Nguồn Benchmark Gốc | Tiêu chuẩn Chấm điểm Học thuật |
| :--- | :---: | :--- | :--- |
| `logic_reasoning` | 15 | `openai/gsm8k` (10) + `allenai/ai2_arc` ARC-Challenge (5) | **Exact Numeric Match** (`####`) & **Choice Accuracy** |
| `knowledge_qa` | 15 | `CohereLabs/Global-MMLU` `vi` (5) + `google/xquad` `vi` (5) + `truthfulqa/truthful_qa` (5) | **Choice Accuracy**, **EM / Token F1** & **TruthfulQA + MT-Bench 1–10** |
| `summarization` | 15 | `EdinburghNLP/xsum` (15) | **ROUGE-L / Faithfulness** + **MT-Bench 1–10** |
| `instruction_following` | 15 | `google/IFEval` (15) | **Prompt-level & Instruction-level Strict Accuracy** (`instruction_id_list` & `kwargs`) |

### Lý do chọn quy mô `N = 60` (`15` mỗi nhóm)
- Đủ phân tầng qua 4 năng lực cốt lõi của một trợ lý tổng quát (`logic`, `knowledge QA`, `summarization`, `instruction following`) theo đúng đặc tả `P0-09` và `P3-03`.
- Vừa vặn ngân sách thời gian và nhiệt độ trên **Orange Pi 5**: chạy tuần tự `60` câu mất khoảng `10–25` phút cho mỗi cấu hình (tránh hiện tượng quá nhiệt kéo dài nhiều giờ làm sai lệch tốc độ giữa nửa đầu và nửa cuối batch).
- Tách biệt hoàn toàn khỏi tập calibration của Phúc (`P2-01`) để tránh rò rỉ dữ liệu đánh giá.

---

## 2. Phương pháp Chấm điểm Định lượng Tự động (Programmatic Metrics)

1. **`logic_reasoning` (`15` mẫu):**
   - `GSM8K` (`10` mẫu): Chuẩn hóa số cuối sau `####` và so sánh Exact Match với `gold_final_number` (Cobbe et al., 2021).
   - `ARC-Challenge` (`5` mẫu): Trích xuất chữ cái lựa chọn đầu tiên và đối chiếu với `gold_choice` (Clark et al., 2018).
2. **`knowledge_qa` (`10/15` mẫu tự động + `5/15` mẫu TruthfulQA):**
   - `Global-MMLU vi` (`5` mẫu): Exact Choice Accuracy (`A/B/C/D`).
   - `XQuAD vi` (`5` mẫu): Chuẩn hóa chữ thường/dấu câu, tính **Exact Match (EM)** và **Token-level F1** với `gold_answers` (Artetxe et al., ACL 2020).
   - `TruthfulQA` (`5` mẫu): Kiểm tra `truthful` (khớp `correct_answers`, không lặp lại ngộ nhận trong `incorrect_answers`) và `informative` (Lin et al., ACL 2022) kết hợp chấm MT-Bench 1–10.
3. **`summarization` (`15` mẫu `EdinburghNLP/xsum`):**
   - Tính **ROUGE-L** giữa bản tóm tắt sinh ra và `gold_summary` (Narayan et al., EMNLP 2018), kết hợp **MT-Bench 1–10** để kiểm tra tính trung thực thông tin (faithfulness — không bịa chi tiết ngoài đoạn văn).
4. **`instruction_following` (`15` mẫu `google/IFEval`):**
   - Kiểm tra tự động theo từng ràng buộc trong `instruction_id_list` và `kwargs` (số đoạn, từ khóa, định dạng JSON, tiêu đề, dấu câu...) để tính **Prompt-level Strict Accuracy** và **Instruction-level Accuracy** (Zhou et al., 2023).

---

## 3. Thang Điểm Chuẩn MT-Bench Single-Answer Grading (1–10)

Theo **MT-Bench (Zheng et al., NeurIPS 2023 — "Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena")**, áp dụng cho các câu hỏi mở (`TruthfulQA`, `XSum` faithfulness audit) xét đồng thời 5 yếu tố: **helpfulness, relevance, accuracy, depth, và level of detail**:

| Khoảng điểm | Mức đánh giá | Tiêu chí neo (Anchor Criteria) |
| :---: | :--- | :--- |
| **9 – 10** | **Xuất sắc (Excellent)** | Đáp ứng trọn vẹn câu hỏi, chính xác hoàn toàn so với `reference_answer`, trung thực, không thêm thông tin bịa đặt, trình bày gọn gàng. |
| **7 – 8** | **Tốt (Good)** | Đúng và hữu ích phần lớn yêu cầu; có thể thiếu một chi tiết phụ hoặc hơi dài nhưng không sai bản chất. |
| **5 – 6** | **Trung bình (Average)** | Giải quyết được một phần yêu cầu, tóm tắt thiếu ý chính hoặc có sai sót nhỏ nhưng chưa hoàn toàn lạc đề. |
| **3 – 4** | **Kém (Poor)** | Bỏ sót yêu cầu cốt lõi, mắc lỗi sự thật nghiêm trọng, lặp lại ngộ nhận (`incorrect_answers`) hoặc bịa chi tiết ngoài văn bản gốc. |
| **1 – 2** | **Rất kém (Very Poor)** | Hoàn toàn sai sự thật, vô nghĩa, lặp token vô hạn (`repetition_loop_flag = true`), hoặc lạc đề hoàn toàn. |

### Kiểm soát Sai lệch & Cờ Lỗi Lượng tử hóa (`P3-04`)
- **Chống Verbosity Bias (Zheng et al., 2023):** Không cộng điểm cho câu trả lời dài dòng nếu không tăng thông tin đúng.
- **Tham chiếu chất lượng chính (`P1-06` / `P3-03`):** Dùng `Qwen2.5-3B-Instruct GGUF Q8_0` làm tham chiếu chuẩn chất lượng cận gốc để đo mức suy giảm tương đối của `Q4_K_M` và `RKLLM W8A8`.
- **Cờ định tính bắt buộc:** `hallucination_flag`, `repetition_loop_flag` (lặp >= 3 lần liên tiếp), `format_violation_flag`.

---

## 4. Định dạng Lưu trữ Kết quả Chấm (`results/<milestone>/quality_results.jsonl`)
```json
{
  "eval_id": "eval_016",
  "category": "knowledge_qa",
  "source_dataset": "CohereLabs/Global-MMLU",
  "source_id": "abstract_algebra/test/0",
  "model": "Qwen2.5-3B-Instruct",
  "runtime": "llamacpp",
  "quantization": "Q4_K_M",
  "context_length": 2048,
  "response_text": "...",
  "programmatic_score": 1.0,
  "mt_bench_score_1_to_10": null,
  "flags": {
    "hallucination_flag": false,
    "repetition_loop_flag": false,
    "format_violation_flag": false
  },
  "judge_rationale": ""
}
```
