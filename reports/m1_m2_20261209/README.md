# Báo cáo tiếp nối V0 — 09/12/2026

- `SLM_M1_M2_Progress_20261209.pptx`: 12 slides có text, sơ đồ và biểu đồ PowerPoint chỉnh sửa được.
- `SLM_M1_M2_Progress_20261209.pdf`: bản xuất từ Microsoft PowerPoint để trình chiếu/đọc nhanh.
- `presentation_script.md`, `storyboard.json`: kịch bản, nhịp trình bày, pointer cues, nguồn.
- `claim_ledger.json`: phân biệt số do manifest ghi nhận, số đo live, dự toán và thiết kế thí nghiệm.
- `qa/montage.png`, `qa/slide-*.png`, `qa/render_check.json`: render của PPTX và kiểm tra hình học chữ.

Thiết kế tham chiếu deck V0 có sẵn ở workspace `slides_v0/`: Clean Academic Light, Segoe UI, teal/crimson, nội dung tiếng Việt. Slides mới được dựng độc lập, không sửa deck V0. Dùng skill `visual-first-slide-design` hiện có; không gặp lỗi cần pull/update skill.

```powershell
python reports/m1_m2_20261209/build_deck.py
python reports/m1_m2_20261209/render_qa.py  # Windows + PowerPoint + pywin32 + Pillow
```

Build cần `python-pptx`. Corpus/calibration build cần `transformers` và tokenizer theo model revision đã pin. Không cần trọng số 3B để dựng lại báo cáo. Các nguồn số liệu nội bộ nằm trong repo và được nêu ở footer/notes. Không có ảnh hoặc media bên ngoài.

Phạm vi: báo cáo tiến độ M1–M2, chưa nghiệm thu milestone. Chưa có TTFT callback thật hoặc benchmark 3B trên board. Pilot calibration chưa được chuyển đổi/đánh giá chất lượng. Giữ nguyên worksheet nguồn; xem báo cáo task chi tiết tại `docs/m1_m2_progress_20261209.md`.
