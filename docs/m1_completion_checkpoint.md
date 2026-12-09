# M1 completion checkpoint — 09/12/2026

## Đợt M1/M2 và báo cáo đã hoàn tất

M1/M2 có đủ đầu ra kỹ thuật theo phạm vi context512; dữ liệu được chốt tại993877e. Sau đó mới tạo plan, nội dung và báo cáo16trang trên nhánh `feat/report-m1-m2-complete`, commit4f9d77e, [PR#7](https://github.com/huanight19RaH/edge-slm-research/pull/7). PPTX có6charts native và16notes; PDF16trang, PowerPoint render0lỗi geometry.29tests đạt, auditCPU8 vànativeExcel đạt;68hash evidence khớp trên freshcheckout. PR#5/#6 đã đóng vì được thay thế. Không chạy lại các model/conversion hoặc làm thêm slides cho cùng đợt này.

Không còn jobCPU/NPU của đợt này trên board; xung đã khôi phục. Snapshot cuối board khoảng6.55GiB MemAvailable,49C,chatserviceinactive theo yêu cầu tiếp quản.

Đã gọi APIautomation_update mode delete cho lịchb44da5c5-551a-4ce6-b7f9-6e62ffce54ca nhưng API không trả kết quả. Fallback: kiểm đúngID/chat/repo, chuyển duy nhất tệpautomation.toml ra khỏi thư mục lịch sang bản lưu tại `.runtime/completed_automations/20261209_b44da5c5-551a-4ce6-b7f9-6e62ffce54ca.toml` ởworkspacecha; hash bản lưu khớp và đường dẫn activeconfig không còn. Không sửa DB hoặc lịch khác. Trạng thái APIứngdụng chưa được xác nhận. Nếu một callback cũ còn được gửi, chỉ xử lý kết thúc lịch này qua APIkhi hoạt động lại; không khởi chạy thí nghiệm/report mới. M3/M4 mới là kế hoạch, không tự nhận đã thực hiện.

Các mục đangchạy/bướctới bên dưới là lịch sử trước khi hoàn tất toàn đợt.

## Trạng thái mới nhất: M1/M2 kỹ thuật PASS

CPU8core hoàn tất cảQ4/Q8, mỗi1warmup+5measured,exit0,đủ0-7cputime/affinitytừnglượt,clockmax1.2GHz,nhiệt63.769/66.538C. Hostsession46786 đã kếtthúc/thu kếtquả; không chạy lại. Frequencyprofile đãrestore vàsysfsđộc lập khớpbefore. Audit/raw/summary/bảng4cấu hình/workbook ởresults/m1_completion_20261209/. Excel16 nativeverifypass,source/deloyedhasheskhớp. Xem milestone_acceptance.json vàdocs/m1_m2_technical_acceptance_20261209.md; đây là technicalscope512,không phảiM3/M4/chấtlượng/toànđềtài. Bước tới: review/test/commit/pushm1branch,tíchhợpmain,sauđó mớiviếtplan/nộidungbáocáo,slidesmộtlần theo yêu cầu. Các trạngtháiđangchạy dướiđây là lịch sử.

Ưu tiên hoàn thành M1/M2, không sửa slides. G256 board đã COMPLETED và đủ5lượt; main7b5564c đã push. M2 hai cấu hình Qwen W8A8/G256 có đầy đủ bằng chứng. Đề cương Google và worksheet đọc lại trực tiếp: Qwen HOẶC Llama, không bắt buộc cảhai;6.5GB SI là trần ghi trong đề cương. Không trì hoãn vì thiếuLlama hoặcW4 đã bỏ.

## CPU8core đang chạy

Worktree C:/Users/ADMIN/.codex/worktrees/slm-m1-completion/edge-slm-research, branchfeat/m1-completion, commit99e2c49.29tests đạt, gồm rollbackpartialfailure vàpinnedCPUevidence. Board code dưới `/home/orangepi/slm_codex_runs/20261209/m1_8core_code/benchmarks/`, chạy python3 -m benchmarks.streaming_cpu_baseline. Hostsession46786; output `/home/orangepi/slm_codex_runs/20261209/cpu_8core_cap1200_v1`. Không chạy trùng. Dùng cùngsource/model/prompt256/output128/context512,1warmup+5measured mỗiQ4/Q8. T8/TB8,strictaffinity0-7,poll0, cap1200000kHz trên3policies,governorondemand giữ nguyên. Guard6500000000bytes/80C. Đây là baseline8core được giới hạn xung để phù hợp tản nhiệt, không phải mặc địnhmaxclock.

WarmupQ4 đạt,44.10s,TTFT16.57s,temp60.076C vàactive_pinned_cores đủ0-7. Chưa nhận5lượt trước khi kết thúc cảhai. Rawcpu-observations mỗi0.5s lưu threadcpu_ticks/singletonaffinity/lastcpu vàcurrentpolicyfreq. Cores chỉ được nhận khi cputime tăng với affinitysingleton khôngđổi. Nhiệt/RAMguard50ms giữ nguyên. Frequency_profile.json lưubefore/applied/restored. Cấu hình gốc policy0min=max1800000,policy4/6min408000,max2256000; phải xác nhậnrestore saujob. Board smoke cố ýraise lỗi đã khôi phục đúng cả3policies, receipt `results/m1_completion_20261209/m1_frequency_smoke.json`. Nếu SSHjob/bất thường,SIGKILL hoặcboardreboot, đọcprocess/receiptvàsysfs, khôi phụcmin/max từbefore khi jobkhôngcònchạy; không chỉtinfinally.

## Còn xử lý

ThuCPUcompletion/raw và tái kiểmcounts/8core/clock/nguồn; tổnghợpCPUsummaryvàcomparison4configs. Hiệu chỉnhworkbookmemorybudget theo actual, không cộngRSSvớisystemused hay dùngfilesize nhưpeakRAM. Phầnresidualhệthốngfit theoactual không phảiisolate runtime. Đồng bộdocs/configguard6.5GB SI=6.053596735GiB;ZRAMlzo-rle~4.157GB/priority5 cósẵn đápứngZRAM, khôngresetdataswap để épLZ4 khôngcómodule. Cáccontext512+khảo sátchấtlượngM3khôngphảithiếuM1/M2. Giữ nguyênslides đếnkhi milestonesđượcđóng hoặcgiớihạnđãđượcgiảiquyếtrõ.
