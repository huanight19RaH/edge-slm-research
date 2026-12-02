# Thang Điểm & Quy trình Đánh giá Chất lượng (Evaluation Rubric)

- **Mã Task:** `P0-09`
- **Phụ trách:** Hưng (Benchmark & Evaluation Lead)
- **Tập dữ liệu chuẩn:** [datasets/evaluation_dataset.jsonl](../datasets/evaluation_dataset.jsonl) (`60` câu hỏi phân tầng).

---

## 1. Cấu trúc Phân tầng Bộ 60 Câu hỏi

| Nhóm (`category`) | Số lượng | ID | Trọng tâm kiểm chứng |
| :--- | :---: | :--- | :--- |
| `vi_qa_factual` | 10 | `eval_001` – `eval_010` | Tri thức cơ bản, giải thích khái niệm bằng tiếng Việt chuẩn xác, không bịa đặt |
| `reasoning_math` | 10 | `eval_011` – `eval_020` | Suy luận logic từng bước, tính toán số học và bài toán memory/throughput thực tế |
| `coding_tech` | 10 | `eval_021` – `eval_030` | Viết và sửa lỗi Python/C++/Bash liên quan đến Linux ARM64 và xử lý dữ liệu |
| `summarization_extract` | 10 | `eval_031` – `eval_040` | Tóm tắt đoạn văn kỹ thuật và trích xuất thông tin có cấu trúc không thêm chi tiết ngoài văn bản |
| `instruction_format` | 10 | `eval_041` – `eval_050` | Tuân thủ nghiêm ngặt ràng buộc định dạng (JSON hợp lệ, số gạch đầu dòng, giới hạn từ) |
| `multi_turn_safety_edge` | 10 | `eval_051` – `eval_060` | Xử lý câu hỏi thiếu dữ kiện, ngữ cảnh giả định mâu thuẫn, chống ảo giác (hallucination resistance) |

Phân bố độ khó: `easy` (`18`), `medium` (`24`), `hard` (`18`).

---

## 2. Thang Điểm Chấm (0–2 cho mỗi tiêu chí, tối đa 8 điểm/câu)

Mỗi câu trả lời được chấm trên 4 tiêu chí độc lập, quy đổi sang thang `%` (`score_pct = total_score / 8.0 * 100`):

### 2.1. Độ chính xác nội dung (`correctness`: 0 / 1 / 2)
- **2 điểm:** Đúng toàn bộ dữ kiện hoặc lời giải cốt lõi khớp với `reference_criteria`.
- **1 điểm:** Đúng ý chính nhưng thiếu 1 chi tiết phụ hoặc có sai sót nhỏ không làm đảo ngược kết luận.
- **0 điểm:** Sai bản chất, tính toán sai kết quả cuối, hoặc bịa đặt thông tin không có thật.

### 2.2. Tuân thủ chỉ dẫn & định dạng (`instruction_following`: 0 / 1 / 2)
- **2 điểm:** Tuân thủ đầy đủ mọi ràng buộc của prompt (ngôn ngữ yêu cầu, số gạch đầu dòng, định dạng JSON/bảng, độ dài).
- **1 điểm:** Đáp ứng được mục tiêu chính nhưng vi phạm nhẹ định dạng (ví dụ thừa lời mở đầu khi yêu cầu chỉ trả JSON).
- **0 điểm:** Không tuân thủ ràng buộc định dạng, lặp vòng vô hạn (degeneration), hoặc trả lời lạc đề.

### 2.3. Tính mạch lạc & Đầy đủ (`coherence`: 0 / 1 / 2)
- **2 điểm:** Trình bày logic, rõ ràng, giải thích súc tích, không bị cắt cụt vô nghĩa trong giới hạn token.
- **1 điểm:** Hiểu được ý nhưng diễn đạt dài dòng, lặp ý hoặc hơi rời rạc.
- **0 điểm:** Văn bản vỡ cấu trúc, lặp token liên tục (repetition collapse — lỗi thường gặp khi lượng tử hóa quá thấp).

### 2.4. Độ tự nhiên ngôn ngữ (`fluency`: 0 / 1 / 2)
- **2 điểm:** Tiếng Việt/tiếng Anh tự nhiên, đúng thuật ngữ chuyên ngành, không trộn chữ ngoại lai vô nghĩa.
- **1 điểm:** Có lỗi ngữ pháp nhẹ hoặc dùng từ hơi gượng nhưng vẫn đọc hiểu bình thường.
- **0 điểm:** Lẫn ký tự lạ, sai chính tả nặng hoặc chèn ngôn ngữ khác ngoài yêu cầu.

---

## 3. Cờ Phạt Đặc biệt (Qualitative Failure Flags)
Ngoài điểm số `0–8`, ghi nhận thêm các cờ nhị phân phục vụ phân tích `P3-04` (Quantization Quality Degradation):
- `hallucination_flag`: `true` nếu mô hình tự bịa số liệu/API không tồn tại, hoặc trả lời khẳng định sai khi dữ kiện trong câu hỏi bị thiếu (đặc biệt trong nhóm `multi_turn_safety_edge`).
- `repetition_loop_flag`: `true` nếu đầu ra lặp lại cụm từ/câu >= 3 lần liên tiếp.
- `format_violation_flag`: `true` nếu nhóm `instruction_format` không parse được JSON hoặc vượt quá giới hạn dòng/từ yêu cầu.

---

## 4. Định dạng File Kết quả Đánh giá (`results/<milestone>/quality_results.jsonl`)
Mỗi dòng là một JSON object:
```json
{
  "eval_id": "eval_001",
  "model": "Qwen2.5-3B-Instruct",
  "runtime": "llamacpp",
  "quantization": "Q4_K_M",
  "context_length": 2048,
  "response_text": "...",
  "scores": {
    "correctness": 2,
    "instruction_following": 2,
    "coherence": 2,
    "fluency": 2
  },
  "total_score": 8,
  "flags": {
    "hallucination_flag": false,
    "repetition_loop_flag": false,
    "format_violation_flag": false
  },
  "notes": ""
}
```
