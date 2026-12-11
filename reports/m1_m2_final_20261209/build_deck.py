"""One final evidence-led report after M1/M2 technical completion."""
from pathlib import Path
import json
from theme import Deck,TEAL,RED

HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[1]
R=ROOT/'results/m1_completion_20261209'
cpu=json.loads((R/'cpu_summary.json').read_text(encoding='utf-8'))
rows=json.loads((R/'comparison_four_configs.json').read_text(encoding='utf-8'))
memory=json.loads((R/'empirical_memory_model.json').read_text(encoding='utf-8'))
audit=json.loads((R/'cpu_8core_audit.json').read_text(encoding='utf-8'))
accept=json.loads((R/'milestone_acceptance.json').read_text(encoding='utf-8'))
artifacts={}
for name,folder in [('W8A8','npu_pinned_20261209'),('W8A8_G256','experiment_w8a8_g256_20261209'),('W8A8_G128','experiment_w8a8_g128_20261209')]:
 files=list((ROOT/'results'/folder/'converted').glob('*manifest.json'))
 assert len(files)==1
 artifacts[name]=json.loads(files[0].read_text(encoding='utf-8'))
old_guard=json.loads((ROOT/'results/board_baseline_20261209/cpu_baseline_v2/Q4_K_M/guard-failure-00.json').read_text(encoding='utf-8'))
assert audit['status']=='VERIFIED' and accept['status']=='TECHNICAL_ACCEPTANCE_PASSED'
d=Deck(); f=lambda x,n=2:f'{x:.{n}f}'.replace('.',',')
source='Nguồn: results/m1_completion_20261209/comparison_four_configs.json'
cpu_source='Nguồn: results/m1_completion_20261209/cpu_summary.json; raw CPU evidence'
mem_source='Nguồn: empirical_memory_model.json; workbook_native_verification.json'
cats=['CPU Q4','CPU Q8','NPU W8','NPU G256']

s=d.slide('M1/M2: từ triển khai đến bằng chứng thiết bị','Qwen2.5-3B-Instruct | Orange Pi 5 | Báo cáo kỹ thuật 09/12/2026',source,
 'Nêu phạm vi: M1 và M2 đã có đầu ra kỹ thuật theo protocol512. Chưa nghiệm thu toàn đề tài hoặc chất lượng. W4 đã được bỏ theo yêu cầu người dùng.', 'Typographic scope cover',35)
d.text(s,.75,2.45,11.8,1.7,'CPU đủ 8 lõi\nHai định dạng NPU chạy thành công',36)
d.text(s,.8,4.9,11.5,.8,'Q4_K_M / Q8_0  +  W8A8 / W8A8_G256',26,TEAL)
d.text(s,.8,6.0,11.5,.5,'GVHD: Trần Quốc Khánh | Một model, cùng nguồn đã kiểm chứng',20)

s=d.slide('Đã đạt đầu ra kỹ thuật của M1 và M2','Một lượt làm nóng + năm lượt đo mỗi cấu hình; context 512, 256 token vào / 128 token ra',
 'Nguồn: milestone_acceptance.json; requirements_source_receipt.json',
 'Đề cương cho phép Qwen hoặc Llama, không phải bắt buộc cảhai. M1 dùng CPU 8 lõi có capxung; M2 dùng hai định dạng8bit theo phạm vi sửa đổi. M3/M4 còn mở.', 'Milestone acceptance table')
d.table(s,['Giai đoạn','Bằng chứng đã có','Phạm vi'],[
 ['M1','2 GGUF; 8 lõi; workbook RAM','CPU giới hạn 1,2 GHz'],
 ['M2','W8 và G256; RKNPU xác nhận','5 lượt / định dạng'],
 ['M3/M4','Kế hoạch, chưa có kết quả','Quality / context / stress'],
],[2.0,5.0,4.6],row_h=1.0,size=21)
d.text(s,.8,6.2,11.6,.5,'W4A16 đã bỏ. Chất lượng và hội thoại dài vẫn cần đánh giá.',21,RED)

s=d.slide('Nguồn model và phép đo đã được khóa','Không dùng artifact khác nguồn hoặc model nhỏ thay cho số đo 3B',
 'Nguồn: hf_verified.json; GGUF/RKLLM manifests; configuration.json từng run',
 'Chỉ vào revision và hash sau transfer. Hai runtime cùng source/tokenizer nhưng quantization/backend khác nhau. Cùng input IDs được kiểm ở server/callback.', 'Four protocol evidence blocks')
for x,y,w,head,body in [(.8,2.35,5.6,'Nguồn HF','aa8e725… | 10 tệp hash khớp'),(6.8,2.35,5.6,'CPU runtime','llama.cpp e38ea71 | ARM64'),(.8,4.4,5.6,'NPU runtime','Toolkit/Runtime 1.3.1 | Driver 0.9.8'),(6.8,4.4,5.6,'Đầu vào chung','256 input IDs / 128 output / context 512')]:
 d.box(s,x,y,w,1.65);d.text(s,x+.15,y+.15,w-.3,.5,head,24,TEAL);d.text(s,x+.15,y+.87,w-.3,.65,body,20)

s=d.slide('Cả 8 lõi đều có thời gian CPU tăng','Bằng chứng từ affinity một lõi và CPU ticks, không chỉ tham số threads8',
 'Nguồn: cpu_8core_audit.json; cpu-observations-00…05.json từng GGUF',
 'Mỗi ô là một lõi được quan sát tham gia, không phải100% utilization. Replay cả12lượt, gồm warmup, đều đủ0–7. Xung đọc qua sysfs, không phải đo hardware clock bằng bộ đếm độc lập.', 'Native eight-core participation matrix')
for i in range(8):
 x=.8+i*1.5;d.box(s,x,2.65,1.25,1.35);d.text(s,x+.05,2.85,1.15,.5,'CPU '+str(i),22,TEAL,True);d.text(s,x+.05,3.45,1.15,.4,'có ticks',17)
d.text(s,.9,4.65,11.4,.7,'12/12 lượt đủ lõi 0–7  |  T8 / TB8  |  strict affinity',25,TEAL)
d.text(s,.9,5.75,11.4,.7,'Xung sysfs: 408–1200 MHz; cấu hình gốc đã hoàn nguyên và đọc lại.',21)

s=d.slide('Cấu hình 8 lõi mới giữ dưới guard nhiệt','Q4 đạt 63,8 °C; Q8 đạt 66,5 °C. Guard 80 °C vẫn được giữ nguyên',
 'Nguồn: CPU8 summary; cpu_baseline_v2/Q4_K_M/guard-failure-00.json',
 'LượtT4 cũ từng dừng tại80.384C. Profile mới thay đồng thời sốluồng, capxung vàpolling; chưa ablation từng yếu tố nên không kết luận riêng capxung tạo toàn bộ cải thiện.', 'Native thermal chart')
d.chart(s,['CPU Q4','CPU Q8'],[('Nhiệt đỉnh (°C)',[cpu[q]['peak_thermal_c'] for q in ['Q4_K_M','Q8_0']])],maximum=85)
d.text(s,9.0,2.65,3.3,.75,'Guard: 80 °C',27,RED)
d.text(s,9.0,3.8,3.3,1.4,'Giới hạn 1,2 GHz\nPoll 0\nCùng profile hai GGUF',22)
d.text(s,9.0,5.65,3.3,.75,'T4 cũ: dừng '+f(old_guard['last_sample']['thermal_c'],3)+' °C',19,RED)

s=d.slide('Q8 chờ đầu ngắn hơn, Q4 decode nhanh hơn','Median và IQR từ 5 lượt; CPU 8 lõi có giới hạn xung, model resident',cpu_source,
 'So hai cấu hình trong cùng profile. Không trộn T2/TB1 cũ vào bảng này. Throughput dùng127intervals/128token; bảng không phải điểm chất lượng.', 'CPU result table')
d.table(s,['CPU','TTFT median','IQR TTFT','Intertoken'],[
 [q,f(cpu[q]['ttft_ms']['median']/1000)+' s',f(cpu[q]['ttft_ms']['iqr'])+' ms',f(cpu[q]['intertoken_tokens_per_sec']['median'])+' tok/s'] for q in ['Q4_K_M','Q8_0']],
 [2.6,3.1,2.9,3.0],row_h=1.1,size=21)
d.text(s,.8,5.8,11.5,.65,'Q4 ưu tiên RAM / decode trong phiên này; Q8 có TTFT ngắn hơn.',22,TEAL)

s=d.slide('Ngân sách RAM dùng đúng đơn vị','6,5 GB SI = 6,0536 GiB; Linux thấy 7,7437 GiB',mem_source,
 'Bảng dùng maxsystemtrướcnạp và residualsystemfit chung. Residual không phải scratch cô lập; RSS có overhead khác. Số liệu được hiệu chuẩn tại512, chưa kiểm chứng context dài.', 'Editable memory components table')
d.table(s,['Thành phần (GiB)','Q4_K_M','Q8_0'],[
 ['Tệp weights',f(memory['projections'][0]['weights_gib'],4),f(memory['projections'][6]['weights_gib'],4)],
 ['KV FP16 tại 512',f(36864*512/2**30,4),f(36864*512/2**30,4)],
 ['Hệ thống trước nạp',f(memory['system_before_load_gib'],4),f(memory['system_before_load_gib'],4)],
 ['Dư hệ thống fit',f(memory['empirical_system_residual_gib'],4),f(memory['empirical_system_residual_gib'],4)],
],[5.2,3.2,3.2],row_h=.75,size=20)
d.text(s,.8,6.3,11.5,.45,'Dư hệ thống gồm cả ảnh hưởng cache/ZRAM; chưa cô lập runtime scratch.',19,RED)

s=d.slide('Hiệu chuẩn 512 giải thích số đo hệ thống','So dự toán đã fit với Peak system; context dài vẫn là ngoại suy',mem_source,
 'Q4 khớp vì được dùng để fit residual. Q8 thấp hơn dự toán khoảng0.075GiB. Đây là calibration trong mẫu, không phải validation độc lập hoặc bảo đảm chốngOOM.', 'Native model-versus-observed chart')
d.chart(s,['CPU Q4','CPU Q8'],[('Dự toán (GiB)',[memory['observed_quantizations'][q]['projected_system_gib'] for q in ['Q4_K_M','Q8_0']]),
 ('Peak system (GiB)',[cpu[q]['peak_system_used_gib'] for q in ['Q4_K_M','Q8_0']])],maximum=6)
d.text(s,9.0,2.65,3.3,.9,'Q8: thực thấp hơn\n≈0,075 GiB',24,TEAL)
d.text(s,9.0,4.2,3.3,1.5,'Workbook đã kiểm\ntính lại bằng\nMicrosoft Excel 16',22)
d.text(s,9.0,6.0,3.3,.55,'Chưa đo context dài',18,RED)

s=d.slide('Đọc riêng RSS và RAM hệ thống','Hai đại lượng không cộng chồng; guard 6,054 GiB áp dụng cho system used',source,
 'RSS gồm file-backed pages, còn systemused là heuristic total−available. Các phép chạy khác thời điểm/cache và profile, nên không nhận cấu hình nào luôn tiết kiệm tổngRAM hơn.', 'Native grouped memory chart')
d.chart(s,cats,[('Peak RSS (GiB)',[r['peak_rss_gib'] for r in rows]),('Peak system (GiB)',[r['peak_system_used_gib'] for r in rows])],maximum=6.5)
d.text(s,9.0,2.65,3.3,1.2,'Peak system\nđều dưới trần',23,TEAL)
d.text(s,9.0,4.25,3.3,1.5,'CPU: peak lúc sinh\nNPU: có thêm\nall-phase trong JSON',21)

s=d.slide('ZRAM: dung lượng logic và RAM vật lý','Snapshot sau CPU; ZRAM lzo-rle hiện có được giữ nguyên',
 'Nguồn: results/m1_completion_20261209/board_after_cpu8.txt',
 'Đọc ba cột từ zramctl: logicaldata,compressed,totalphysical. Disksize3.872GiB là dung lượnglogic thiếtbị, không cộng vàoRAM. Không có tracephysicalZRAM liên tục đủ từngCPUrun.', 'Native ZRAM snapshot chart')
d.chart(s,['Logical data','Compressed','Physical total'],[('GiB',[661438464/2**30,208677917/2**30,220102656/2**30])],maximum=.8)
d.text(s,9.0,2.65,3.3,.8,'Disksize: 3,872 GiB',24,TEAL)
d.text(s,9.0,3.9,3.3,1.5,'Physical đang dùng\n≈0,205 GiB\nPriority 5',22)
d.text(s,9.0,5.85,3.3,.65,'Chỉ là snapshot',20,RED)

s=d.slide('W8 và G256 đã chạy thành công trên NPU','Native dtype, hash và thiết bị RKNPU được kiểm; driver giữ nguyên',
 'Nguồn: manifests và runtime logs của W8,G128,G256; npu_summary.json',
 'Hai cấu hình thành công đáp ứng phạm vi M2 đã sửa. G128 có artifact nhưng initIOVAfail,0lượt; không báo tốc độ. RKNPUcard1 vàrenderD129 làalias; W8normalvalidatorcũ cóadjudication riêng.', 'Artifact and execution table')
d.table(s,['Định dạng','Tệp (GB SI)','Board'],[
 ['W8A8',f(artifacts['W8A8']['bytes']/1e9,3),'1 + 5 lượt đạt'],
 ['W8A8_G256',f(artifacts['W8A8_G256']['bytes']/1e9,3),'1 + 5 lượt đạt'],
 ['W8A8_G128',f(artifacts['W8A8_G128']['bytes']/1e9,3),'Init lỗi IOVA; 0 lượt'],
],[3.4,3.3,4.9],row_h=.95,size=21)
d.text(s,.8,6.05,11.5,.6,'W8/G256 đều là 8-bit; không dùng chúng để kết luận về W4A16.',20,RED)

s=d.slide('W8 thường có TTFT thấp nhất trong phép đo','Cùng input IDs và số token sinh; wrapper và cấu hình CPU/NPU khác nhau',source,
 'Chỉ so sánh cấu hình triển khai đã quan sát. CPUcapped1.2GHz, NPUhelperclockgốc; CPUHTTPvàNPUcallback khácscope. Không gọi đây là speedupbackend đã kiểmsoát độc lập.', 'Native four-configuration TTFT chart')
d.chart(s,cats,[('TTFT median (s)',[r['ttft_median_s'] for r in rows])],maximum=20)
d.text(s,9.0,2.65,3.3,.8,'W8: '+f(rows[2]['ttft_median_s'])+' s',28,TEAL)
d.text(s,9.0,3.85,3.3,1.45,'CPU Q4: '+f(rows[0]['ttft_median_s'])+' s\nCPU Q8: '+f(rows[1]['ttft_median_s'])+' s\nG256: '+f(rows[3]['ttft_median_s'])+' s',21)
d.text(s,9.0,5.85,3.3,.55,'Không gồm model load',18,RED)

s=d.slide('G256 chưa cải thiện tốc độ trong protocol này','Intertoken throughput từ 127 khoảng thời gian giữa 128 token',source,
 'G256 chậm hơn W8 thường trong phép đo cùngsource/calibration. Chưa có điểm chất lượng nên không kết luận G256 tệ hơn toàn diện hoặc cần loại bỏ khỏi M3.', 'Native throughput chart')
d.chart(s,cats,[('Intertoken median (tok/s)',[r['intertoken_median_tps'] for r in rows])],maximum=8)
d.text(s,9.0,2.65,3.3,.8,'W8: '+f(rows[2]['intertoken_median_tps'])+' tok/s',26,TEAL)
d.text(s,9.0,3.9,3.3,1.1,'G256: '+f(rows[3]['intertoken_median_tps'])+' tok/s\nRSS cao hơn W8',22)
d.text(s,9.0,5.55,3.3,1.0,'Chất lượng vẫn\nchưa biết',22,RED)

s=d.slide('Giới hạn quyết định cách diễn giải','M1/M2 kỹ thuật đã đạt, không thay cho nghiệm thu toàn đề tài',
 'Nguồn: milestone_acceptance.json; giới hạn của protocol và nguồn yêu cầu',
 'Nêu mộtprompt, khôngrandomthứtự, capxung vàkhácwrapper. Chưa cócrossmemberreproduction; đã córeplayraw vànativeExcel. M3/M4 mới xử lýquality,longcontext,stress.', 'Evidence boundaries table')
d.table(s,['Đã kiểm chứng','Điều còn chưa biết'],[
 ['Nguồn/hash, actualCPU/NPU','Chất lượng 60 câu và điểm từng nhóm'],
 ['1 + 5 lượt tại context 512','Context2048/4096 và stress 15 lượt'],
 ['8 lõi, nhiệt/RAM, restore','Hiệu năng ở xung tối đa / năng lượng'],
 ['Replay raw + Excel native','Reproduction bởi thành viên khác'],
],[5.4,6.2],row_h=.85,size=20)
d.text(s,.8,6.4,11.5,.4,'Tiêu chí tổng thể context 2048 / 6,8 GB còn thuộc các bước tiếp theo.',19,RED)

s=d.slide('M3/M4 có kế hoạch và đầu ra kiểm chứng','Kế hoạch tiếp theo, chưa thực hiện và chưa có kết quả',
 'Nguồn: đề cương M3/M4; report_plan.md; giới hạn graph RKLLM hiện tại',
 'Thứtự: context vàquality trước, rồi tốiưu/chathội thoại. GraphNPU hiệnmax2048 nên4096 cầncompile tươngthích. Q8thamchiếuquantized,khôngphảiFP16groundtruth.', 'Next-milestone experiment matrix')
d.table(s,['Bước','Thử nghiệm','Đầu ra cần'],[
 ['M3 Context','512 / 1024 / 2048 / 4096','RAM, swap, latency, lỗi'],
 ['M3 Quality','60 câu; rubric 15/nhóm','Trả lời gốc + điểm từng câu'],
 ['M4 Nhiệt','Tách cooling/clock/poll/threads','Clock, nhiệt và latency'],
 ['M4 Hội thoại','15 lượt tích lũy lịch sử','RAM/TTFT/nhiệt từng lượt'],
],[2.4,5.0,4.2],row_h=.85,size=19)
d.text(s,.8,6.4,11.5,.4,'NPU 4096 cần graph mới; không chỉ đổi tham số runtime.',19,RED)

s=d.slide('Bàn giao bằng raw evidence và bước tiếp rõ','Dữ liệu kỹ thuật đã ở main; báo cáo trên nhánh riêng',
 'Nguồn: technical acceptance993877e; manifests,rawlogs và các bảng kèm theo',
 'Kết thúc bằng lựa chọn hiệu năng tạm thờiW8thường, không gọi làtốt nhấtchấtlượng. Bàn giao workbook,raw,bảng4config vàplanM3/M4; đềnghị reviewnhóm bằng evidence, không yêu cầu phêduyệt lặp.', 'Evidence handoff and provisional choice',40)
d.box(s,.8,2.4,11.6,1.1);d.text(s,1,2.65,11.2,.65,'Ưu tiên hiệu năng hiện tại: NPU W8A8 thường',27,TEAL)
d.text(s,.9,4.0,11.5,1.4,'Đã có: raw events + telemetry + hashes + workbook RAM\nBước tiếp: M3 context và chất lượng, theo plan đã ghi',24)
d.text(s,.9,5.95,11.5,.6,'Giữ G256 làm đối chứng; chưa chọn cấu hình sản phẩm chỉ từ tốc độ.',21,RED)

notes=[
 'Mở bằng hai đầu ra đã đạt: CPU tám lõi và hai định dạng NPU. Chỉ đây là phạm vi M1/M2 tại context512; chất lượng và nghiệm thu toàn đề tài còn ở M3/M4. W4 đã được người dùng bỏ.',
 'Chỉ vào từng hàng M1, M2 rồi M3/M4. Đề cương cho chọn Qwen hoặc Llama, nhóm đã khóa Qwen3B. M1 có giới hạn xung được ghi rõ; M2 thay W4 bằng G256 đã chạy thực.',
 'Đi từ revision đến runtime và input IDs. Mười tệp nguồn đã hash khớp, sau chuyển board lại kiểm checksum. Hai backend cùng nguồn nhưng khác quantization; không coi là phép đo riêng tác động backend.',
 'Chỉ vào tám ô lõi. Các ô biểu diễn CPU time tăng trên luồng ghim vào một lõi, không phải 100% utilization. Cả hai model, gồm warm-up, đều có đủ tám lõi ở12/12 lượt. Xung đọc qua sysfs.',
 'Chỉ hai cột nhiệt rồi ngưỡng80°C. Lượt T4 cũ dừng tại80,384°C. Profile mới đổi cùng lúc số luồng, capxung và polling; chưa ablation để quy nguyên nhân cho riêng một thay đổi. Cấu hình gốc đã khôi phục.',
 'Đọc TTFT rồi throughput. Trong cùng profile tám lõi, Q8 phản hồi đầu sớm hơn nhưng Q4 sinh tiếp nhanh hơn. Không trộn số T2/TB1 cũ vào bảng. IQR chỉ từ năm lượt một prompt, chưa khái quát mọi tác vụ.',
 'Giải thích trần6,5GB SI khác6,5GiB. Bảng cộng các thành phần của mô hình hệ thống. Dư fit0,0869GiB chứa ảnh hưởng cache/ZRAM; không phải lượng scratch runtime đã được đo riêng.',
 'Chỉ Q4 khớp và Q8 còn khoảng0,075GiB dư dự toán. Đây là hiệu chuẩn trong mẫu. Đổi context trong Excel chỉ kiểm công thức, không thay thử nghiệm context dài trên board. Workbook đã được tính lại bằng Excel16.',
 'Phân biệt hai màu RSS và system used. RSS chứa file-backed pages, trong khi system used dựa vào total−available. Không cộng hai cột. CPU peak thuộc generation; NPU còn có all-phase riêng trong JSON.',
 'Giải thích logical data, compressed và total physical. Disksize khoảng3,872GiB là dung lượng logic của thiết bị, không cộng thành RAM vật lý. Snapshot sau CPU ghi total physical khoảng0,205GiB; chưa có trace liên tục đủ từng lượt.',
 'Đọc hai hàng thành công trước, rồi G128 thất bại. G128 có artifact nhưng init lỗi IOVA nên có0lượt, không có tốc độ hợp lệ. W8/G256 đều có native dtype và RKNPU evidence; driver không đổi.',
 'Chỉ cột W8 thấp nhất và bốn số bên phải. Đây là so cấu hình triển khai: CPU bị cap1,2GHz, NPU helper dùng clock gốc; TTFT HTTP và callback khác phạm vi. Không gọi đây là speedup backend đã cô lập.',
 'Chỉ W8 và G256. G256 chậm hơn và có RSS cao hơn trong protocol này. Chưa có điểm chất lượng nên giữ G256 làm đối chứng M3; chưa đánh giá mô hình tốt hơn toàn diện.',
 'Nêu một prompt, thứ tự không random, khác profile xung và chu kỳ nhiệt. Đã replay raw evidence và kiểm Excel native; chưa gán thành viên khác đã reproduction. Context dài, quality và stress vẫn chưa chạy.',
 'Thứ tự đề xuất là context và quality trước, sau đó tối ưu nhiệt và hội thoại. Graph RKLLM hiện max2048 nên4096 cần artifact tương thích. Q8 CPU là tham chiếu quantized, không phải FP16 ground truth. Plan chưa có kết quả.',
 'Chốt lựa chọn hiệu năng tạm thời là W8 thường. Không chọn cấu hình sản phẩm chỉ từ tốc độ. Bàn giao raw logs, hash, workbook và plan; review nhóm có thể dựa trên hồ sơ kỹ thuật đã push.'
]
assert len(notes)==len(d.story)
for row,slide,note in zip(d.story,d.prs.slides,notes):
 row['speaker_notes']=note
 slide.notes_slide.notes_text_frame.text=f'{note}\nNguồn: {row["source"]}\nThời lượng: {row["timing_seconds"]} giây.'
d.prs.save(HERE/'SLM_M1_M2_Final_20261209.pptx')
(HERE/'storyboard.json').write_text(json.dumps(d.story,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
ledger={'audience':'Nhóm nghiên cứu báo cáo kỹ thuật với giảng viên hướng dẫn','evidence_commit':'993877e',
 'scope':'Technical M1/M2 atcontext 512, one selected Qwen3B; approvedW4replacement',
 'comparison':rows,'memory_model':memory,'cpu_audit':audit,'npu_artifacts':artifacts,'old_guard_evidence':old_guard,'sources':[
 'results/m1_completion_20261209/comparison_four_configs.json','results/m1_completion_20261209/cpu_summary.json',
 'results/m1_completion_20261209/empirical_memory_model.json','results/m1_completion_20261209/cpu_8core_audit.json',
 'results/m1_completion_20261209/board_after_cpu8.txt','results/m1_completion_20261209/requirements_source_receipt.json',
 'results/npu_pinned_20261209/npu_summary.json','results/experiment_w8a8_g256_20261209/npu_summary.json',
 'results/experiment_w8a8_g128_20261209/board_init_failed/','docs/m1_m2_technical_acceptance_20261209.md',
 'results/board_baseline_20261209/cpu_baseline_v2/Q4_K_M/guard-failure-00.json'],
 'limits':accept['limits'],'external_media':[],'slides':d.story}
(HERE/'claim_ledger.json').write_text(json.dumps(ledger,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(HERE/'presentation_script.md').write_text('# Kịch bản báo cáo M1/M2\n\n'+'\n\n'.join(
 f'## Trang {r["slide"]}: {r["headline"]}\n\n{r["speaker_notes"]}\n\nNguồn: {r["source"]}. Thời lượng: {r["timing_seconds"]}giây.' for r in d.story)+'\n',encoding='utf-8')
print('Built',len(d.prs.slides),'final slides after technical acceptance')
