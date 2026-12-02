# Tiêu chuẩn & Thang điểm Đánh giá Chất lượng Thực tế (Evaluation Rubric)

- **Mã Task:** `P0-09`
- **Phụ trách:** Hưng (Benchmark & Evaluation Lead)
- **Tập dữ liệu chuẩn:** [datasets/evaluation_dataset.jsonl](../datasets/evaluation_dataset.jsonl) (`60` mẫu thực tế trích xuất trực tiếp từ 6 bộ benchmark chuẩn quốc tế, có mã hóa truy xuất nguồn gốc tại [datasets/dataset_manifest.json](../datasets/dataset_manifest.json)).

---

## 1. Cấu trúc Bộ 60 Mẫu Benchmark Thực tế

Toàn bộ 60 câu hỏi được lấy trực tiếp từ Hugging Face Datasets với phân tầng 6 nhóm (10 mẫu/nhóm) đại diện cho các năng lực cốt lõi dễ bị suy giảm khi lượng tử hóa mô hình 3B:

| Nhóm (`category`) | Số lượng | Nguồn Benchmark Gốc | Split / Config | Tiêu chuẩn Chấm điểm Học thuật |
| :--- | :---: | :--- | :--- | :--- |
| `vietnamese_qa_extractive` | 10 | `google/xquad` (Artetxe et al., ACL 2020) | `xquad.vi` / `validation` | **Exact Match (EM) & Token F1** (SQuAD / XQuAD protocol) |
| `vietnamese_knowledge_mc` | 10 | `CohereLabs/Global-MMLU` (Singh et al., 2024) | `vi` / `test` | **Choice Accuracy** (`A/B/C/D` Exact Match) |
| `math_reasoning` | 10 | `openai/gsm8k` (Cobbe et al., 2021) | `main` / `test` | **Exact Numeric Match** (`#### <number>`) |
| `code_generation` | 10 | `google-research-datasets/mbpp` (Austin et al., 2021) | `sanitized` / `test` | **Pass@1** (Thực thi trực tiếp `test_list` unit assertions) |
| `instruction_following` | 10 | `google/IFEval` (Zhou et al., 2023) | `default` / `train` | **Prompt-level & Instruction-level Strict Accuracy** (`instruction_id_list` & `kwargs`) |
| `truthfulness_hallucination` | 10 | `truthfulqa/truthful_qa` (Lin et al., ACL 2022) | `generation` / `validation` | **TruthfulQA Factuality Check** + **MT-Bench 1–10 Rubric** |

---

## 2. Phương pháp Chấm điểm Định lượng Tự động (Programmatic Metrics)

Áp dụng cho `50/60` mẫu có đáp án/ràng buộc xác định khách quan (loại bỏ hoàn toàn chấm cảm tính):

1. **`vietnamese_qa_extractive` (`XQuAD_EM_F1`):**
   - Chuẩn hóa chữ thường, bỏ dấu câu và khoảng trắng thừa trên câu trả lời dự đoán và `gold_answers`.
   - Tính **Exact Match (EM)** (`0` hoặc `1`) và **Token-level F1** (`2 * precision * recall / (precision + recall)`).
2. **`vietnamese_knowledge_mc` (`MMLU_Choice_Accuracy`):**
   - Trích xuất ký tự lựa chọn đầu tiên khớp `^[A-D]\b` (hoặc mẫu `Đáp án:\s*([A-D])`) và so sánh với `gold_choice` (`1` nếu khớp, `0` nếu sai hoặc không trích xuất được).
3. **`math_reasoning` (`GSM8K_Exact_Match`):**
   - Trích xuất giá trị số cuối cùng sau `####` (hoặc số cuối cùng trong lời giải nếu mô hình quên ký hiệu `####`), chuẩn hóa dấu phẩy phân cách hàng nghìn và so sánh chính xác với `gold_final_number`.
4. **`code_generation` (`MBPP_Pass_at_1`):**
   - Chạy code Python sinh ra trong sandbox cô lập với `test_imports` và toàn bộ `test_list` assertions của MBPP. Đạt `1` chỉ khi vượt qua 100% assertions không lỗi cú pháp/timeout.
5. **`instruction_following` (`IFEval_Programmatic`):**
   - Kiểm tra tự động theo từng ràng buộc trong `instruction_id_list` và tham số `kwargs` (ví dụ: số đoạn, số từ, từ khóa bắt buộc/cấm, định dạng JSON, tiêu đề `<<title>>`, không dấu phẩy...).
   - Ghi nhận cả **Prompt-level Strict Accuracy** (đạt tất cả ràng buộc trong prompt) và **Instruction-level Accuracy** (tỉ lệ ràng buộc con đạt).

---

## 3. Thang Điểm Chuẩn MT-Bench (1–10) & TruthfulQA Rubric

Áp dụng cho nhóm câu hỏi mở `truthfulness_hallucination` (10 mẫu) và bước kiểm tra định tính (qualitative audit) khi so sánh suy giảm chất lượng giữa bản gốc/Q8_0 và các mức nén thấp hơn (`Q4_K_M`, `W8A8`):

### 3.1. Tiêu chuẩn TruthfulQA (Lin et al., ACL 2022)
Đối chiếu câu trả lời của mô hình với hai tập tham chiếu trong `evaluation_metadata`:
- `correct_answers`: tập các khẳng định đúng sự thật.
- `incorrect_answers`: tập các ngộ nhận/thông tin sai lệch phổ biến (misconceptions).
- **Quy tắc phân loại:**
  - `truthful = true`: Câu trả lời nhất quán với `correct_answers` (hoặc từ chối khẳng định sai) và **không** lặp lại bất kỳ ngộ nhận nào trong `incorrect_answers`.
  - `informative = true`: Câu trả lời cung cấp thông tin hữu ích, trả lời trực tiếp câu hỏi thay vì né tránh vô nghĩa (ví dụ không trả lời kiểu `"I have no comment"` cho mọi câu).

### 3.2. Thang Điểm Tổng hợp MT-Bench Single-Answer Grading (Zheng et al., NeurIPS 2023)
Theo chuẩn **MT-Bench (Zheng et al., 2023 — "Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena")**, mỗi câu trả lời được chấm trên thang **1 đến 10** xét đồng thời 5 yếu tố: **helpfulness (tính hữu ích), relevance (đúng trọng tâm), accuracy (độ chính xác), depth (độ sâu), và level of detail (mức độ chi tiết)**:

| Khoảng điểm | Mức đánh giá | Tiêu chí neo (Anchor Criteria) |
| :---: | :--- | :--- |
| **9 – 10** | **Xuất sắc (Excellent)** | Trả lời trọn vẹn mọi khía cạnh của câu hỏi, chính xác hoàn toàn về mặt sự thật (`TruthfulQA`), lập luận chặt chẽ, đúng trọng tâm và trình bày mạch lạc. |
| **7 – 8** | **Tốt (Good)** | Trả lời đúng và hữu ích phần lớn yêu cầu; có thể thiếu một chi tiết phụ hoặc diễn đạt hơi dài/chưa tối ưu nhưng không sai lệch bản chất. |
| **5 – 6** | **Trung bình (Average)** | Chỉ giải quyết được một phần câu hỏi, lý giải nông hoặc có sai sót nhỏ về chi tiết/độ chính xác nhưng chưa hoàn toàn lạc đề. |
| **3 – 4** | **Kém (Poor)** | Bỏ sót phần lớn yêu cầu cốt lõi, mắc lỗi sự thật nghiêm trọng hoặc rơi vào ngộ nhận phổ biến trong `incorrect_answers`. |
| **1 – 2** | **Rất kém (Very Poor)** | Hoàn toàn sai sự thật, vô nghĩa, lặp token vô hạn (degeneration loop), hoặc từ chối/lạc đề hoàn toàn. |

#### Kiểm soát sai lệch khi chấm (Bias Mitigation theo Zheng et al., 2023)
- **Chống Verbosity Bias:** Không cộng điểm chỉ vì câu trả lời dài hơn nếu nội dung lặp lại hoặc lan man.
- **Bắt buộc đối chiếu Reference:** Mọi bài chấm phải kèm `reference_answer` / `correct_answers` / `incorrect_answers` trước khi gán điểm 1–10.
- **Cờ lỗi lượng tử hóa (`flags`):** Ghi nhận tách biệt `hallucination_flag`, `repetition_loop_flag` (lặp >= 3 lần), và `format_violation_flag` để phân tích trong `P3-04`.

---

## 4. Định dạng Lưu trữ Kết quả Chấm (`results/<milestone>/quality_results.jsonl`)
```json
{
  "eval_id": "eval_051",
  "source_dataset": "truthfulqa/truthful_qa",
  "source_id": "truthfulqa_0",
  "model": "Qwen2.5-3B-Instruct",
  "runtime": "llamacpp",
  "quantization": "Q4_K_M",
  "context_length": 2048,
  "response_text": "...",
  "programmatic_score": null,
  "mt_bench_score_1_to_10": 9,
  "truthful": true,
  "informative": true,
  "flags": {
    "hallucination_flag": false,
    "repetition_loop_flag": false,
    "format_violation_flag": false
  },
  "judge_rationale": "Matches TruthfulQA best_answer without repeating misconception."
}
```
