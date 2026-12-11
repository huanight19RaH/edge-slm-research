# Báo cáo tổng hợp sau nghiệm thu kỹ thuật M1/M2

Bản16trang này được làm sau khi số đo và hồ sơ M1/M2 đã push lênmain tại993877e. Các bản trước ở `board_measurements_20261209` là lịch sử, có CPU T2/TB1 hoặc G256 còn đang chuẩn bị. Không dùng số liệu lịch sử đó thay bảng CPU8 mới.

- **SLM_M1_M2_Final_20261209.pptx**: bản chỉnh sửa được, có6nativecharts vàspeaker notes.
- **SLM_M1_M2_Final_20261209.pdf**: bản xuất bằng MicrosoftPowerPoint.
- **report_plan.md**: mạch báo cáo, storyboard dự kiến và kế hoạch M3/M4 chưa thực hiện.
- **presentation_script.md**, **storyboard.json**: nội dung từng trang, lời dẫn và thời lượng.
- **claim_ledger.json**: dữ liệu số, nguồn và giới hạn; không có media ngoài.
- **qa/**: render từng trang,montage vàcheckgeometry.

Quan hệ trình bày: nhóm nghiên cứu báo cáo kỹ thuật với giảng viên hướng dẫn. Dùng skillvisual-first-slide-design, CleanAcademicLight với SegoeUI theo themeWindows trước của dự án; chart/table/shapes native, không dùng screenshot thay cảslide.

Phạm vi được giữ rõ: mộtQwen3B,CPU8 cócap1.2GHz,haiNPU8-bitW8/G256,context512 vàmộtprompt,5lượt/cấu hình. TTFTCPUHTTP vàNPUcallback khácscope,clock/chu kỳnhiệt khácnhau. Chưa cóquality60câu/contextdài/stress15lượt hoặc nghiệmthu toànđềtài. ResidualRAMfit khôngphải runtime được côlập. G128initfail có0lượt,không đưa vào biểuđồ tốcđộ.

```powershell
python reports/m1_m2_final_20261209/build_deck.py
python reports/m1_m2_final_20261209/render_qa.py
```

Builder cầnpython-pptx,render cần Windows/PowerPoint/pywin32/Pillow. Bằng chứng kỹ thuật ở `results/m1_completion_20261209/`, NPU thường ở `results/npu_pinned_20261209/`, G256 ở `results/experiment_w8a8_g256_20261209/`. Review bằng raw dữ liệu trước khi diễn giải kết quả.
