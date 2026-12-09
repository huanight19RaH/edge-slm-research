"""Evidence-led editable board-results deck, continuing the project's V0 style."""
import json
from pathlib import Path
from theme import Deck, TEAL, RED

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
CPU_ROOT=ROOT/'results/board_baseline_20261209'
cpu=json.loads((CPU_ROOT/'cpu_summary.json').read_text(encoding='utf-8'))
npu_path=ROOT/'results/npu_pinned_20261209/npu_summary.json'
npu=json.loads(npu_path.read_text(encoding='utf-8')) if npu_path.exists() else None
if npu is not None and npu['status']!='COMPLETED': npu=None
rebuilt=json.loads((CPU_ROOT/'gguf_rebuilt_manifest.json').read_text(encoding='utf-8'))
q4,q8=cpu['Q4_K_M'],cpu['Q8_0']
d=Deck()
fmt=lambda v,n=2:f'{v:.{n}f}'.replace('.',',')
cpu_source='Nguồn: results/board_baseline_20261209/cpu_summary.json; raw events và telemetry kèm theo'

s=d.slide('SLM ngoại tuyến: kết quả trên Orange Pi 5','Milestone 1–2 | Phúc — Nhật — Hưng | 09/12/2026',
          'Nguồn: đề cương NCKH; phép đo trực tiếp trên board và manifest đã xác minh',
          'Giới thiệu đây là dữ liệu 3B mới trên thiết bị, tiếp nối báo cáo setup V0. Phân biệt phần đã đo với giới hạn chưa thể nghiệm thu.',
          'Typographic cover',35)
d.text(s,.7,2.5,11.8,1.5,'Từ dự toán bộ nhớ\nđến TTFT và tốc độ đo thực tế',37)
d.text(s,.7,4.75,11.5,1.05,'Mô hình: Qwen2.5-3B-Instruct\nGiảng viên hướng dẫn: Trần Quốc Khánh',22)
d.text(s,.7,6.1,11.6,.5,'CPU Q4/Q8 và NPU W8A8: đủ 5 lượt đo / cấu hình' if npu else 'CPU Q4/Q8: đủ 5 lượt đo mỗi cấu hình',22,TEAL)

s=d.slide('CPU: Q4 giảm RAM, Q8 giảm TTFT','Một prompt cố định, model resident, bỏ warm-up; không suy rộng sang mọi tác vụ',
          cpu_source,'Chỉ vào cột TTFT rồi Peak RSS. Chọn cấu hình theo ưu tiên thực tế: RAM, độ trễ đầu tiên và tốc độ decode không có cùng thứ hạng.',
          'Native editable result table')
d.table(s,['CPU','TTFT median','Decode median','Peak RSS'],[
    ['Q4_K_M',fmt(q4['ttft_ms']['median']/1000)+' s',fmt(q4['decode_tokens_per_sec']['median'])+' tok/s',fmt(q4['peak_rss_gib'])+' GiB'],
    ['Q8_0',fmt(q8['ttft_ms']['median']/1000)+' s',fmt(q8['decode_tokens_per_sec']['median'])+' tok/s',fmt(q8['peak_rss_gib'])+' GiB'],
],[2.5,3.0,3.0,3.1],row_h=1.05,size=21)
d.text(s,.75,5.55,11.7,.95,'Cấu hình ổn định đã chọn: 2 luồng decode / 1 luồng prefill\n256 token đầu vào, 128 token đầu ra, context 512',22,TEAL)

s=d.slide('Nguồn model và runtime đã được khóa','10 tệp nguồn hash thực tế khớp manifest; tạo lại GGUF và hash sau khi chuyển board',
          'Nguồn: hf_verified.json; gguf_rebuilt_manifest.json; configuration.json từng cấu hình',
          'Theo chuỗi nguồn đến phép đo. Hai GGUF cũ trên board khác manifest nên không dùng làm baseline mới. Artifact tạo lại có receipt riêng, không nhận là byte-identical với file Phúc.',
          'Editable provenance chain')
for x,w,head,body in [(.75,3.35,'Nguồn HF','aa8e725…\n10/10 hash khớp'),(4.7,3.35,'Chuyển đổi','llama.cpp b12776\ne38ea719…'),(8.65,3.8,'Orange Pi 5','Hash sau transfer\nserver ARM cùng commit')]:
    d.box(s,x,2.65,w,2.0); d.text(s,x+.18,2.85,w-.36,.5,head,24,TEAL)
    d.text(s,x+.18,3.55,w-.36,.95,body,20)
d.text(s,4.18,3.25,.4,.6,'→',28,TEAL); d.text(s,8.13,3.25,.4,.6,'→',28,TEAL)
d.text(s,.8,5.55,11.4,.95,'Weights ở ngoài Git; repo lưu lệnh, SHA256, raw stream và telemetry',22)

s=d.slide('Dung lượng nhỏ hơn không đồng nghĩa nhanh hơn','GiB của tệp GGUF đã tạo lại; không dùng dung lượng tệp thay cho Peak RAM',
          'Nguồn: gguf_rebuilt_manifest.json; cpu_summary.json',
          'Chỉ vào Q4 nhỏ hơn Q8 nhưng TTFT ở bảng trước lại dài hơn. Chưa cô lập được nguyên nhân kernel; đây là quan sát của phiên đo, không kết luận tổng quát về mọi quantization.',
          'Editable artifact-size chart')
sizes=[rebuilt['artifacts'][q]['bytes']/2**30 for q in ('Q4_K_M','Q8_0')]
d.chart(s,['Q4_K_M','Q8_0'],[('Dung lượng tệp (GiB)',sizes)],maximum=4)
d.text(s,9.0,2.65,3.2,.75,fmt(sizes[0])+' / '+fmt(sizes[1])+' GiB',25,TEAL)
d.text(s,9.0,3.85,3.2,1.65,'Phải đo riêng\nprefill, decode\nvà bộ nhớ resident',23)

s=d.slide('TTFT được đo từ sự kiện token đầu','Trục giây bắt đầu từ request; model đã resident, prompt cache tắt',
          cpu_source,'Giải thích không lấy prefill_ms thay cho TTFT. Trong phép đo này hai giá trị gần nhau vì model resident, nhưng hai đại lượng vẫn có phạm vi đo khác nhau.',
          'Native TTFT chart')
d.chart(s,['Q4_K_M','Q8_0'],[('TTFT median (s)',[q4['ttft_ms']['median']/1000,q8['ttft_ms']['median']/1000])],maximum=45)
d.text(s,9.05,2.55,3.1,.8,'n = 5 / cấu hình',25,TEAL)
d.text(s,9.05,3.65,3.1,1.9,'IQR TTFT\nQ4: '+fmt(q4['ttft_ms']['iqr'])+' ms\nQ8: '+fmt(q8['ttft_ms']['iqr'])+' ms',21)
d.text(s,9.05,5.8,3.1,.55,'Không gồm model load',18,RED)

s=d.slide('Q4 decode nhanh hơn một chút trong phiên đo','Báo median và IQR; cùng 128 token sinh, greedy, bỏ warm-up',
          cpu_source,'Độ khác biệt chỉ áp dụng cấu hình và prompt này. Token throughput từ timing native được giữ cùng raw token events; không gọi đây là điểm chất lượng ngôn ngữ.',
          'Native decode-speed chart')
d.chart(s,['Q4_K_M','Q8_0'],[('Decode median (tok/s)',[q4['decode_tokens_per_sec']['median'],q8['decode_tokens_per_sec']['median']])],maximum=8)
d.text(s,9.0,2.5,3.3,.8,fmt(q4['decode_tokens_per_sec']['median'])+' / '+fmt(q8['decode_tokens_per_sec']['median']),28,TEAL)
d.text(s,9.0,3.65,3.3,1.65,'IQR decode\nQ4: '+fmt(q4['decode_tokens_per_sec']['iqr'],3)+'\nQ8: '+fmt(q8['decode_tokens_per_sec']['iqr'],3),21)
d.text(s,9.0,5.65,3.3,.75,'Chưa đánh giá chất lượng',20,RED)

s=d.slide('Tách dung lượng tệp, RSS và RAM hệ thống','Ba đại lượng khác nhau; các cột không cộng chồng và không thay thế cho nhau',
          cpu_source,'RSS gồm cả các trang file đang resident; MemTotal trừ MemAvailable là heuristic bộ nhớ hệ thống, có tính reclaimability của page cache. Không cộng RSS vào system used.',
          'Native grouped memory chart')
d.chart(s,['Q4_K_M','Q8_0'],[
    ('Tệp GGUF',sizes),('Peak RSS',[q4['peak_rss_gib'],q8['peak_rss_gib']]),
    ('Peak system used',[q4['peak_system_used_gib'],q8['peak_system_used_gib']])],w=8.1,maximum=6.5)
d.text(s,9.1,2.65,3.1,.7,'Đơn vị: GiB',24,TEAL)
d.text(s,9.1,3.8,3.1,1.8,'6,5 GB SI\n= 6,0536 GiB\nNgưỡng giám sát phiên đo',21)

s=d.slide('Tản nhiệt đã thay đổi cấu hình thí nghiệm','Hai warm-up 4 luồng decode dừng tại guard 80°C; giữ nguyên các log thất bại',
          'Nguồn: cpu_baseline_v1/v2; telemetry v3; thermal trips đọc trực tiếp từ kernel',
          'Không gọi 80 độ là giới hạn tuyệt đối của chip. Kernel có passive trips 75 và 85 độ, critical 115 độ. Phiên đã đạt vẫn có thể chạm passive trip; chưa đo tần số để xác lập mức throttling.',
          'Thermal evidence and protocol adaptation')
d.table(s,['Phiên','Decode / Prefill','Đỉnh quan sát','Kết quả'],[
    ['v1','4 / 4','80,384°C','Dừng warm-up'],
    ['v2','4 / 2','80,384°C','Dừng warm-up'],
    ['v3 Q4','2 / 1',fmt(q4['peak_thermal_c'],3)+'°C','5 lượt đạt'],
    ['v3 Q8','2 / 1',fmt(q8['peak_thermal_c'],3)+'°C','5 lượt đạt'],
],[2.1,3.1,3.3,3.1],row_h=.75,size=20)
d.text(s,.8,6.25,11.5,.4,'Đây là cấu hình theo điều kiện board hiện tại; chưa phải tối ưu cuối cùng',20,RED)

probe=json.loads((CPU_ROOT/'resident_memory_probe.json').read_text(encoding='utf-8-sig'))['records'][0]['memory']
s=d.slide('Overhead cần đo lại theo đúng runtime','Snapshot Q4 resident: anonymous và file-backed đều đáng kể',
          'Nguồn: resident_memory_probe.json, smaps_rollup; snapshot, không phải Peak',
          'Nhấn mạnh snapshot này chỉ phân loại anonymous/file-backed. Chưa quy toàn bộ anonymous cho repack hoặc workspace. Cần thí nghiệm riêng trước khi kết luận nguyên nhân.',
          'Native memory-attribution chart')
d.chart(s,['Q4 resident'],[('PSS anonymous',[probe['Pss_Anon_bytes']/2**30]),
                         ('PSS file-backed',[probe['Pss_File_bytes']/2**30])],maximum=4)
d.text(s,9.0,2.6,3.2,1.0,fmt(probe['Pss_Anon_bytes']/2**30)+' GiB anonymous',24,TEAL)
d.text(s,9.0,4.0,3.2,1.5,'Giả định runtime\n0,45 GiB cần\nđược hiệu chỉnh',23,RED)

s=d.slide('NPU dùng cùng nguồn model và calibration','W8A8, RKLLM Toolkit 1.3.1; chuyển đổi và chạy board là hai bước nghiệm thu riêng',
          'Nguồn: results/npu_pinned_20261209; calibration_pilot_manifest.json',
          'Nêu pin source, calibration và runtime hash. Chỉ công nhận thực thi khi callback, token count, device evidence và raw log hợp lệ. Nếu thiếu summary hoàn tất thì trang này chỉ báo trạng thái chuẩn bị.',
          'Editable NPU verification pipeline')
stages=[('Source','10 tệp hash khớp'),('Calibration','24 mẫu VI/EN'),('W8A8 artifact','Đã kiểm chứng' if npu else 'Đang kiểm chứng'),('Board','5 lượt đạt' if npu else 'Chưa có kết quả cuối')]
for i,(head,body) in enumerate(stages):
    x=.75+i*3.12; d.box(s,x,2.75,2.8,1.8)
    d.text(s,x+.15,2.95,2.5,.5,head,23,TEAL)
    d.text(s,x+.15,3.7,2.5,.8,body,20)
d.text(s,.8,5.6,11.4,.95,'Pilot calibration chưa chứng minh chất lượng lượng tử hóa\nCần bộ đánh giá độc lập ở milestone 3',22,RED)

if npu:
    s=d.slide('Đối chiếu CPU và NPU trên cùng token IDs','Cùng 256 token vào / 128 token ra; cả backend và quantization đều thay đổi',
              'Nguồn: cpu_summary.json; npu_summary.json; raw token/callback events',
              'TTFT CPU có transport loopback, NPU tính từ lời gọi RKLLM tới callback. CPU T2/TB1, NPU 3 cores với helper CPU [4,5,6,7]. Thông lượng ở bảng dùng 127 intertoken intervals cho 128 token. Không quy toàn bộ chênh lệch cho NPU.',
              'Cross-backend comparison table')
    d.table(s,['Cấu hình','TTFT median','Intertoken tok/s','Peak RSS'],[
        ['CPU Q4',fmt(q4['ttft_ms']['median']/1000)+' s',fmt(q4['intertoken_tokens_per_sec']['median']),fmt(q4['peak_rss_gib'])+' GiB'],
        ['CPU Q8',fmt(q8['ttft_ms']['median']/1000)+' s',fmt(q8['intertoken_tokens_per_sec']['median']),fmt(q8['peak_rss_gib'])+' GiB'],
        ['NPU W8A8',fmt(npu['ttft_ms']['median']/1000)+' s',fmt(npu['intertoken_tokens_per_sec']['median']),fmt(npu['peak_rss_gib'])+' GiB'],
    ],[2.6,3.0,3.2,2.8],row_h=.95,size=21)
    d.text(s,.8,6.15,11.5,.5,'Số đo theo một prompt hiệu năng; không phải điểm chất lượng mô hình',21,RED)
else:
    s=d.slide('So sánh CPU–NPU cần chờ đủ bằng chứng','Không thay số thiếu bằng kết quả model nhỏ hoặc artifact khác nguồn',
              'Nguồn: hồ sơ nguồn model và trạng thái pipeline NPU',
              'Giữ bảng CPU đã đo và trạng thái NPU rõ ràng. Chỉ thêm số NPU khi phép đo hoàn tất và kiểm chứng token/backend.',
              'Evidence readiness table')
    d.table(s,['Bằng chứng','CPU Q4/Q8','NPU W8A8'],[
        ['Source/hash','Đã xác minh','Đã khóa đầu vào'],
        ['5 lượt đo','Đã đủ','Chưa có summary cuối'],
        ['Chất lượng 60 câu','Chưa chạy','Chưa chạy'],
    ],[4.0,3.8,3.8],row_h=1,size=21)

s=d.slide('M2 chuyển sang định dạng chạy được trên board','Quyết định 09/12: bỏ W4A16, giữ nguyên driver; kiểm chứng biến thể RKLLM khác',
          'Nguồn: docs/m2_scope_decision_20261209.md; yêu cầu người dùng trong chat',
          'Phạm vi đã được người dùng đổi. W4A16 không còn là blocker nghiệm thu hiện tại. Tuy nhiên không xem conversion hoặc SDK hỗ trợ là bằng chứng model chạy được; cấu hình thứ hai phải đạt protocol trên board.',
          'Approved scope and acceptance table')
d.table(s,['Định dạng','Bằng chứng hiện tại','Vai trò M2'],[
    ['W8A8 thường','5 lượt đo hợp lệ','Đối chứng đã có'],
    ['W8A8_G128','Conversion đạt; init lỗi','Bằng chứng giới hạn'],
    ['W8A8_G256','Pipeline chuyển đổi đã khởi chạy','Ứng viên cần kiểm chứng'],
],[3.1,4.4,4.1],row_h=1,size=20)
d.text(s,.8,6.15,11.5,.5,'Tiêu chí biến thể mới: hash + init + 1 warm-up + 5 lượt + guard',20,TEAL)

s=d.slide('G128 chưa vượt qua bước khởi tạo NPU','Conversion exit 0 và hash deploy khớp; board exit 3, chưa sinh token',
          'Nguồn: results/experiment_w8a8_g128_20261209/board_init_failed/',
          'Đọc lỗi kernel rồi chỉ vào ranh giới init. Không có TTFT hay throughput G128. Lỗi IOVA không đủ để kết luận thiếu RAM hệ thống; không sửa driver. Chuyển sang G256, giữ source/calibration/context và hybrid_rate để thử một yếu tố.',
          'Annotated kernel evidence and next candidate')
d.box(s,.8,2.6,11.5,1.6)
d.text(s,1.0,2.85,11.0,1.0,'failed to allocate IOVA: -12\ndma map 3085697024 fail',25,RED)
d.text(s,.85,4.7,5.5,1.3,'Đã xác minh\nArtifact 4,098 GB; card1 / RKNPU',22,TEAL)
d.text(s,6.8,4.7,5.5,1.3,'Chưa có phép đo\n0 lượt, chưa có tốc độ',22,RED)
d.text(s,.85,6.3,11.5,.4,'Bước tiếp: G256, cùng source / calibration / context2048 / hybrid_rate0',19)

s=d.slide('Thí nghiệm tiếp theo cần tách từng yếu tố','Ưu tiên kiểm chứng nguyên nhân và chất lượng trước khi chọn cấu hình cuối',
          'Nguồn: thiết kế đề xuất dựa trên kết quả phiên đo; chưa có kết quả các phép thử này',
          'Nêu đây là kế hoạch, chưa phải kết luận. Tách kiểm soát tản nhiệt và số luồng, kiểm tra no-repack, rồi đánh giá 60 câu độc lập và độ nhạy calibration.',
          'Experiment design matrix')
d.table(s,['Câu hỏi','Biến thay đổi','Bằng chứng cần'],[
    ['Nhiệt / số luồng','Tản nhiệt; T/TB, từng yếu tố','TTFT, decode, clock, nhiệt'],
    ['Overhead runtime','Repack on/off, cùng artifact','smaps, Peak RAM, tốc độ'],
    ['Chất lượng / calibration','24/48/96 mẫu; tập eval tách','60 câu, rubric, raw answers'],
],[3.4,4.4,3.8],row_h=1,size=20)
d.text(s,.8,6.15,11.5,.5,'Chưa có kết luận chất lượng, năng lượng hoặc tính mới nghiên cứu',21,RED)

s=d.slide('Bàn giao bằng raw logs và tiêu chí rõ ràng','Phần đã đo có thể tái kiểm; các giới hạn còn lại giữ minh bạch',
          'Nguồn: bảng task và báo cáo phương pháp đi kèm; Git branches pipeline và báo cáo',
          'Kết thúc bằng phần đã có: source pin, CPU measurements, calibration và trạng thái NPU. W4A16 đã bỏ khỏi phạm vi. M2 cần biến thể thứ hai chạy thực thành công; M1 cần xử lý giới hạn nhiệt/số luồng và dự toán RAM. Bộ chất lượng 60 câu thuộc M3.',
          'Milestone evidence handoff table',45)
d.table(s,['Hạng mục','Bằng chứng hiện có','Bước tiếp'],[
    ['CPU 3B','2 GGUF; 5 lượt/config; raw TTFT','Review cấu hình và memory model'],
    ['NPU W8A8','5 lượt đạt' if npu else 'Source và pipeline đã khóa','Kiểm chứng biến thể nhóm trên board'],
    ['Báo cáo','Slides editable; ledger; script','Đối chiếu task và người phụ trách'],
],[2.6,4.9,4.1],row_h=1,size=20)
d.text(s,.8,6.15,11.4,.5,'M1: giới hạn nhiệt / RAM; M2: xác minh biến thể thứ hai chạy thành công',21,RED)

HERE.mkdir(parents=True,exist_ok=True)
d.prs.save(HERE/'SLM_M1_M2_Board_Results_20261209.pptx')
(HERE/'storyboard.json').write_text(json.dumps(d.story,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
ledger={'measured_cpu':{q:{k:v for k,v in row.items() if k!='configuration'} for q,row in cpu.items()},
        'm2_scope_decision':'docs/m2_scope_decision_20261209.md','g128_board_status':'INIT_FAILED','g128_measured_runs':0,
        'npu_summary_available':npu is not None,'measured_npu':npu,'source_model_revision':'aa8e72537993ba99e69dfaafa59ed015b17504d1',
        'sources':['results/board_baseline_20261209/cpu_summary.json','results/board_baseline_20261209/gguf_rebuilt_manifest.json',
                   'results/board_baseline_20261209/hf_verified.json','results/board_baseline_20261209/resident_memory_probe.json',
                   'results/npu_pinned_20261209/npu_summary.json',
                   'https://github.com/airockchip/rknn-llm/blob/release-v1.3.1/doc/Rockchip_RKLLM_SDK_EN_1.3.1.pdf'],
        'assumptions_and_limits':['One fixed performance prompt; 5 repeated measurements/configuration',
                                 'Not a quality benchmark; ignore_eos enabled for fixed output token count',
                                 'CPU T2/TB1 chosen after guarded T4 warm-up attempts',
                                 'RSS and system memory heuristic are not additive',
                                 'CPU loopback request-to-token and NPU call-to-callback scopes differ',
                                 'Thermal trips may influence frequency; no clock-frequency trace'],
        'external_media':[],'audience':'Nhóm nghiên cứu báo cáo kỹ thuật với giảng viên hướng dẫn'}
ledger['sources'].extend(['docs/m2_scope_decision_20261209.md',
                         'results/experiment_w8a8_g128_20261209/board_init_failed/configuration.json',
                         'results/experiment_w8a8_g128_20261209/board_init_failed/kernel_allocation.txt','results/board_baseline_20261209/thermal_policy.json',
                         'results/npu_pinned_20261209/npu_baseline_v2/device_adjudication.json',
                         'https://docs.google.com/document/d/1eQ5kiUGckMUm1CKcXKvRExY3z1ymAbZcZOwwp8W0BuQ/edit',
                         'https://docs.google.com/spreadsheets/d/14dfPCgszUc5OLg9uEnSHKUJufZ4IZte3gsSTCzoZH0Y/edit#gid=201'])
(HERE/'claim_ledger.json').write_text(json.dumps(ledger,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(HERE/'presentation_script.md').write_text('# Kịch bản báo cáo số đo trên board\n\n'+ '\n\n'.join(
    f'## Slide {r["slide"]} — {r["headline"]}\n\n{r["speaker_notes"]}\n\nNguồn: {r["source"]}; thời lượng {r["timing_seconds"]} giây.' for r in d.story)+'\n',encoding='utf-8')
print(f'Built {len(d.prs.slides)} evidence-led slides; NPU verified summary={npu is not None}')
