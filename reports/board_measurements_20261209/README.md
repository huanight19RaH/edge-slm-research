# Báo cáo số đo trên board — 09/12/2026

15 slides tiếp nối báo cáo V0, theo skill visual-first-slide-design: Clean Academic Light, Segoe UI, teal/crimson, biểu đồ và sơ đồ PowerPoint chỉnh sửa được. Quan hệ trình bày: nhóm nghiên cứu báo cáo kỹ thuật với giảng viên hướng dẫn.

- `SLM_M1_M2_Board_Results_20261209.pptx`: bản editable.
- `SLM_M1_M2_Board_Results_20261209.pdf`: xuất bằng Microsoft PowerPoint.
- `presentation_script.md`, `storyboard.json`: lời dẫn, pointer cues, timing và nguồn.
- `claim_ledger.json`: số đo và giới hạn; không dùng dry-run hoặc model nhỏ thay kết quả3B.
- `qa/`: render từng trang, montage, geometry check.

Nguồn chính là CPU summary và NPU summary cùng raw events/telemetry trong `results/`. Model source đã pin và hash thực tế; mỗi cấu hình có1 warm-up +5 lượt đo, prompt256/output128. CPU T2/TB1 thích nghi theo nhiệt; NPU 3 cores và helper CPU[4,5,6,7]. TTFT scope khác wrapper; intertoken throughput dùng cùng127 khoảng giữa128 event. Chưa đánh giá60 câu chất lượng hoặc năng lượng.

Theo quyết định người dùng 09/12, W4A16 được bỏ khỏi phạm vi M2, không chỉnh driver. M2 hướng tới W8A8 thường và một biến thể được hỗ trợ thực sự chạy trên board. G128 conversion đạt nhưng board init lỗi IOVA, 0 lượt đo; G256 đang chuyển đổi trên nhánh pipeline riêng. Không dùng conversion success thay benchmark success. NPU card1/renderD129 được đối chiếu cùng driver RKNPU và lưu device adjudication, không sửa receipt gốc để che validator cũ.

```powershell
python reports/board_measurements_20261209/build_deck.py
python reports/board_measurements_20261209/render_qa.py
```

Build cần python-pptx; render cần Windows + PowerPoint + pywin32 + Pillow. Không có media bên ngoài; nguồn diagram/chart là dữ liệu dự án.
