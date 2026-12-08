"""Editable continuation of workspace V0 deck; visual-first Clean Academic Light.
Build: python reports/m1_m2_20261209/build_deck.py
Requires python-pptx. PowerPoint is used separately for rendered QA/PDF.
"""
import json
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.chart.data import CategoryChartData

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
INK, TEAL, RED, MUTED, RULE = '131516','107895','9A2515','666666','D3D3D3'
PALE = 'F2F8FA'
prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
story = []
claims = []
manifest = json.loads((ROOT/'p1/results/p1_01_gguf_3b_manifest.json').read_text(encoding='utf-8'))
snapshot = json.loads((ROOT/'results/m1_m2_20261209/board_snapshot.json').read_text(encoding='utf-8-sig'))
cal = json.loads((ROOT/'datasets/calibration_pilot_manifest.json').read_text(encoding='utf-8'))
GIB = 2**30


def text(s, x, y, w, h, content, size=22, color=INK, bold=False):
    shape = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = shape.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(.02)
    tf.margin_top = tf.margin_bottom = Inches(.02)
    for i, line in enumerate(content.split('\n')):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = line
        p.font.name = 'Segoe UI'
        p.font.size = Pt(size)
        p.font.color.rgb = RGBColor.from_string(color)
        p.font.bold = bold
        p.space_after = Pt(9)
    return shape


def rect(s,x,y,w,h,color=PALE):
    sh=s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x),Inches(y),Inches(w),Inches(h))
    sh.shadow.inherit = False
    sh.fill.solid(); sh.fill.fore_color.rgb=RGBColor.from_string(color); sh.line.fill.background()
    return sh


def slide(head, sub, source, artifact, cue, seconds=60):
    s=prs.slides.add_slide(prs.slide_layouts[6])
    text(s,.55,.35,12.2,.68,head,30).name='Title'
    text(s,.55,1.08,12.2,.58,sub,18,TEAL).name='Subtitle'
    rect(s,.55,6.92,12.2,.012,RULE)
    text(s,.55,7.02,11.8,.3,source,10,MUTED)
    text(s,12,7.02,.65,.3,f'{len(prs.slides):02}',10,MUTED)
    s.notes_slide.notes_text_frame.text=f'{cue}\nThời lượng: {seconds} giây.\nNguồn: {source}\nXem docs/m1_m2_progress_20261209.md và claim_ledger.json để đối chiếu đầy đủ.'
    story.append({'slide':len(prs.slides),'takeaway':head,'headline':head,'visual_artifact':artifact,
                  'annotations':sub,'speaker_notes':cue,'source':source,'timing_seconds':seconds})
    return s


def table(s, headers, rows, widths, y=2.0, row_h=.75, size=19):
    x=.65
    for value,w in zip(headers,widths):
        text(s,x,y,w,.5,value,size,TEAL,True); x+=w
    rect(s,.65,y+.53,sum(widths),.016,RULE)
    for r,row in enumerate(rows):
        x=.65
        for value,w in zip(row,widths):
            text(s,x,y+.72+r*row_h,w,row_h-.05,str(value),size); x+=w
    rect(s,.65,y+.70+len(rows)*row_h,sum(widths),.016,RULE)


def chart(s,kind,categories,series,x,y,w,h,maximum=None):
    data=CategoryChartData(); data.categories=categories
    for label,values in series: data.add_series(label,values)
    c=s.shapes.add_chart(kind, Inches(x), Inches(y), Inches(w), Inches(h), data).chart
    c.chart_style=2; c.has_legend=len(series)>1
    if c.has_legend:
        c.legend.position=XL_LEGEND_POSITION.BOTTOM; c.legend.include_in_layout=False
        c.legend.font.size=Pt(13)
    for i,ser in enumerate(c.series):
        ser.format.fill.solid(); ser.format.fill.fore_color.rgb=RGBColor.from_string([TEAL,RED,'B8C7CC','666666'][i%4])
        ser.format.line.color.rgb=RGBColor.from_string([TEAL,RED,'B8C7CC','666666'][i%4])
    c.category_axis.tick_labels.font.size=Pt(15)
    c.value_axis.tick_labels.font.size=Pt(13)
    c.value_axis.minimum_scale=0
    if maximum is not None: c.value_axis.maximum_scale=maximum
    c.value_axis.has_major_gridlines=True
    return c


s=slide('SLM ngoại tuyến trên Orange Pi 5','Báo cáo tiến độ milestone 1–2 | Tiếp nối V0 | 09/12/2026',
        'Nguồn: đề cương NCKH; worksheet; repo edge-slm-research','Typographic cover',
        'Mở đầu với câu hỏi: đã có bằng chứng nào để đi từ setup sang benchmark 3B? Đây là báo cáo tiến độ, chưa phải nghiệm thu M1 hoặc M2.',35)
text(s,.7,2.5,11.6,1.5,'Từ pipeline đã chạy thử\nđến thí nghiệm 3B có thể kiểm chứng',36)
text(s,.7,4.75,11.6,1.05,'Phúc — Nhật — Hưng\nGiảng viên hướng dẫn: Trần Quốc Khánh',21)
text(s,.7,6.05,11.5,.5,'M1: chuẩn bị CPU  |  M2: giới hạn dtype và calibration pilot',20,TEAL)

s=slide('M1 có artifact; số đo 3B còn thiếu','Dung lượng GGUF và workbook đã có; chưa có benchmark CPU/NPU 3B hợp lệ',
        'Nguồn: p1/results/; docs/setup_review.md; snapshot board ngày 09/12','Evidence status table',
        'Chỉ vào cột bằng chứng trước, rồi cột còn thiếu. Không suy diễn từ smoke 0.5B/0.6B thành hiệu năng 3B.')
table(s,['Mốc','Đã có','Còn thiếu'],[
    ['M1','Manifest 2 GGUF; memory workbook','Hash tại board; CPU baseline 3B'],
    ['M2','Toolchain smoke; calibration pilot','Artifact 3B; NPU smoke + benchmark'],
    ['Tích hợp','P1 của Phúc đã merge main','Nhánh báo cáo riêng để review'],
], [1.2,5.0,5.4],row_h=1.03)
text(s,.75,6.15,11.6,.5,'Milestone chỉ đóng khi deliverable được kiểm chứng đúng thiết bị',22,RED)

s=slide('Cùng model gốc, hai đường thực thi','Khóa model revision, tokenizer và prompt trước khi đối chiếu CPU với NPU',
        'Nguồn: setup/quantization/model_manifest.json; configs/models.yaml','Editable experiment flow',
        'Theo đường trái sang phải. Hai nhánh cùng nguồn model nhưng khác cả runtime và định dạng lượng tử hóa; so sánh không cô lập riêng lợi ích NPU.')
rect(s,.7,2.65,3.1,1.7); text(s,.9,2.9,2.7,1.3,'Qwen2.5-3B\nrevision aa8e725…\nHost chuyển đổi',21)
text(s,3.95,3.1,.6,.7,'→',30,TEAL)
rect(s,4.65,2.15,3.55,1.3); text(s,4.85,2.35,3.15,.95,'GGUF Q8_0 / Q4_K_M\nCó manifest 3B',20)
rect(s,4.65,4.1,3.55,1.3); text(s,4.85,4.3,3.15,.95,'RKLLM W8A8\n3B chưa có bằng chứng',20)
text(s,8.4,2.5,.55,.6,'→',30,TEAL); text(s,8.4,4.45,.55,.6,'→',30,TEAL)
text(s,9.15,2.3,3.2,1.0,'CPU ARM\nllama.cpp',24)
text(s,9.15,4.25,3.2,1.0,'NPU RK3588S\nRKLLM 1.3.1',24)
text(s,.75,6.05,11.6,.55,'Chạy tuần tự trên board; kiểm tra hash artifact trước mỗi phiên đo',21,RED)

q8=manifest['artifacts']['Q8_0']['bytes']/GIB
q4=manifest['artifacts']['Q4_K_M']['bytes']/GIB
f16=manifest['artifacts']['F16']['bytes']/GIB
s=slide('Q4_K_M giảm 41,26% dung lượng tệp','Đối chiếu với Q8_0 cùng model 3B; đây chưa phải mức giảm Peak RAM',
        'Nguồn: p1/results/p1_01_gguf_3b_manifest.json — máy Phúc, 02/12/2026','Native editable bar chart',
        'Chỉ vào hai cột Q8 và Q4. Kích thước này do manifest ghi nhận; chưa tự hash lại tệp trọng số tại board. F16 là trung gian tham chiếu.')
chart(s,XL_CHART_TYPE.COLUMN_CLUSTERED,['F16','Q8_0','Q4_K_M'],[('Dung lượng tệp (GiB)',[f16,q8,q4])],.7,2,7.5,4.45,6.5)
text(s,8.65,2.5,3.6,.7,'3,0598 → 1,7974 GiB',23,TEAL,True)
text(s,8.65,3.55,3.6,1.95,'Trọng số nhỏ hơn\nkhông tự chứng minh\ntốc độ cao hơn hay\nchất lượng tương đương',22)
text(s,8.65,5.55,3.5,.7,'Cần đo trên ARM64',21,RED)
claims.append({'slide':4,'claim':'file_size_reduction_q4_vs_q8_percent','value':100*(1-q4/q8),'source':'p1/results/p1_01_gguf_3b_manifest.json','status':'computed_from_reported_file_sizes_not_rehashed'})

s=slide('GQA giữ KV FP16 ở 144 MiB tại 4096','2 × 36 layers × 2 KV heads × 128 head_dim × 2 bytes = 36 KiB/token',
        'Nguồn: setup/quantization/model_manifest.json; công thức KV FP16','Native editable line chart',
        'Đọc trục token và MiB. Đây là mô hình lý thuyết cache FP16 một chuỗi; runtime có thể cấp phát toàn context, alignment hoặc cache dtype khác.')
chart(s,XL_CHART_TYPE.LINE_MARKERS,['512','1024','2048','4096'],[('KV FP16 (MiB)',[18,36,72,144])],.7,2.1,7.7,4.4,160)
text(s,8.8,2.5,3.4,1,'36 KiB/token',29,TEAL)
text(s,8.8,3.65,3.4,1.9,'Context phải chứa cả\nprompt, special tokens\nvà phần sinh mới',22)
text(s,8.8,5.6,3.4,.7,'Không phải số đo RSS',19,RED)
claims.append({'slide':5,'claim':'fp16_kv_mib_at_4096','value':144,'source':'pinned architecture, 2*36*2*128*2*4096/2**20','status':'theoretical'})

s=slide('Ngân sách dự toán chưa bảo đảm tránh OOM','Context 4096, OS 0,55 GiB + runtime 0,45 GiB là giả định cần hiệu chỉnh',
        'Nguồn: p1/results/p1_03_memory_budget.json; assumptions P1-03','Editable stacked memory bars',
        'Chỉ phần trọng số, cache rồi overhead. Mô hình tính cho môi trường nhàn rỗi giả định; board đang bận không có cùng overhead. 6.5 GB SI khác 6.5 GiB.')
chart(s,XL_CHART_TYPE.BAR_STACKED,['Q4_K_M','Q8_0'],[
    ('Weights',[q4,q8]),('KV FP16',[.140625,.140625]),('OS + runtime (giả định)',[1,1])],.7,2.05,8.1,4.45,6.5)
text(s,9.0,2.35,3.3,.75,'2,9380 / 4,2005 GiB',23,TEAL)
text(s,9.0,3.4,3.3,1.35,'6,5 GB SI\n= 6,0536 GiB',24,RED)
text(s,9.0,5.0,3.3,1.25,'ZRAM không phải\nRAM vật lý bổ sung',21)

total=snapshot['memtotal_bytes']/GIB; avail=snapshot['memavailable_bytes']/GIB
used=snapshot['system_used_bytes']/GIB
s=slide('Board đang có workload cạnh tranh RAM','Snapshot SSH trực tiếp ngày 09/12; chưa phải trạng thái OS idle',
        'Nguồn: results/m1_m2_20261209/board_snapshot.json; thời điểm UTC lưu trong JSON','Annotated native memory bar and telemetry',
        'Chỉ vùng đang dùng và khả dụng. Một Python khoảng 3.25 GiB RSS cùng desktop đang hoạt động. Không dừng workload của nhóm để lấy số đẹp; cần phiên đo được bố trí riêng.')
chart(s,XL_CHART_TYPE.BAR_STACKED,['RAM Linux'],[('Đang dùng (total − available)',[used]),('MemAvailable',[avail])],.7,2.25,7.9,2.65,8)
text(s,8.85,2.5,3.4,.9,f'{avail:.2f} GiB khả dụng',25,RED)
text(s,8.85,3.7,3.4,1.3,f'MemTotal: {total:.3f} GiB\nNhiệt độ: {int(snapshot["thermal_millicelsius"])/1000:.1f} °C',21)
text(s,.8,5.4,11.5,.95,'Chưa thấy GGUF 3B trong thư mục model dự án\nBước tiếp: chuyển model, hash lại và chọn phiên board nhàn rỗi',23)
claims.append({'slide':7,'claim':'live_memavailable_gib','value':avail,'source':'results/m1_m2_20261209/board_snapshot.json','status':'live_busy_snapshot_not_idle'})

s=slide('W4A16 bị chặn trên RK3588 ở SDK 1.3.1','Đây là giới hạn của cấu hình đã khóa; cần giữ blocker trong nghiệm thu M2',
        'Nguồn: Rockchip RKLLM SDK EN 1.3.1, tr.19–20; xem URL đầy đủ trong notes','Compatibility table with explicit blocker',
        'SDK đã được đọc trực tiếp. W8A8_G128 là ứng viên cùng 8-bit grouped; không gọi nó là W4A16 hoặc tự xem là phương án thay thế đã được duyệt.')
table(s,['Nền tảng','SDK liệt kê','Ý nghĩa cho nhóm'],[
    ['RK3588','W8A8; grouped G128/256/512','W4A16 không hỗ trợ'],
    ['RK3576 / RV1126B','W4A16 và grouped; W8A8','Không phải board đề tài'],
    ['Đối chứng đề xuất','W8A8 so với W8A8_G128','Cần duyệt phạm vi và smoke'],
],[2.5,5.0,4.2],row_h=1.0,size=19)
text(s,.75,6.0,11.7,.65,'Không chuyển cấu hình unsupported thành kết quả “đạt M2”',22,RED)
s.notes_slide.notes_text_frame.text+='\nhttps://github.com/airockchip/rknn-llm/blob/release-v1.3.1/doc/Rockchip_RKLLM_SDK_EN_1.3.1.pdf'

s=slide('Calibration pilot đã tách khỏi evaluation','24 mẫu gốc | 12 chủ đề | 12 VI + 12 EN | tokenizer revision đã khóa',
        'Nguồn: datasets/calibration_pilot_manifest.json; build_calibration_pilot.py','Language distribution and manifest artifact',
        'Giới thiệu đây là pilot ngắn, không phải tập tối ưu. Kiểm tra trùng 10 từ liên tiếp không chứng minh hết rò rỉ ngữ nghĩa. Chưa chạy chuyển đổi với tập này.')
chart(s,XL_CHART_TYPE.COLUMN_CLUSTERED,['Tiếng Việt','English'],[('Số mẫu',[12,12])],.8,2.1,5.3,4.35,15)
text(s,6.65,2.3,5.7,.7,'90–124 input tokens / mẫu',25,TEAL)
text(s,6.65,3.35,5.5,1.75,'Có SHA256 và nguồn từng mẫu\nRKLLM JSON: input + target\nKhông trùng chuỗi 10 từ với eval',21)
text(s,6.65,5.5,5.5,.85,'Cần thí nghiệm độ nhạy\ntrước khi chọn tập chính thức',22,RED)

s=slide('TTFT cần đo tới token đầu tiên','Runner đã sửa: prefill_ms riêng, TTFT chưa đo được thì để null',
        'Nguồn: benchmarks/benchmark_runner.py; tests/test_measurement_integrity.py','Editable request timing diagram',
        'Theo trục thời gian. Prefill là một phần đường đi; TTFT còn chứa phần xử lý request và token đầu. Chiều dài thanh chỉ mô tả thứ tự, không phải tỷ lệ số đo.')
for x,w,label,c in [(1,2.2,'Request', 'B8C7CC'),(3.25,3.7,'Prefill',TEAL),(7,2.1,'Token 1',RED),(9.15,2.7,'Decode', '666666')]:
    rect(s,x,2.6,w,.8,c); text(s,x+.15,2.79,w-.3,.5,label,22,'FFFFFF')
rect(s,1,3.85,8.1,.035,RED); text(s,1,4.03,8.5,.6,'TTFT: request → callback token đầu',24,RED)
text(s,1,5.2,11.2,.95,'Đã sửa thêm: drain log tránh đầy pipe; vendor MB không thay RSS MiB\nCác lần CLI nạp lại model chưa phải warm steady-state',21)

s=slide('Ba phép thử có thể làm rõ trade-off','Giả thuyết nghiên cứu; chưa có kết quả và chưa xác lập tính mới',
        'Nguồn: thiết kế đề xuất trong docs/m1_m2_progress_20261209.md','Experiment comparison matrix',
        'Nêu biến thay đổi và biến giữ cố định. Chỉ bắt đầu sau khi baseline hợp lệ; ưu tiên phép thử có thể bác bỏ giả thuyết thay vì chỉ tìm một tốc độ cao.')
table(s,['Thay đổi','Giữ cố định','Câu hỏi cần trả lời'],[
    ['W8A8 → G128','Model, SDK, calibration, context','Chất lượng đổi lấy RAM/tốc độ?'],
    ['24 / 48 / 96 mẫu','Chủ đề, VI/EN, tokenizer, seed','Bao nhiêu calibration là đủ?'],
    ['4 / 6 / 8 threads','Artifact, prompt, nhiệt độ','big.LITTLE có lợi ở mức nào?'],
],[3.0,4.6,4.1],row_h=1.0,size=19)
text(s,.75,6.05,11.6,.5,'Báo median/IQR, ≥5 lần đo; chấm riêng bốn nhóm chất lượng',21,TEAL)

s=slide('Đóng M1 trước, rồi kiểm chứng NPU 3B','Ưu tiên bằng chứng trên board thay vì thêm cấu hình chưa đối chứng',
        'Nguồn: task P1-02…P2-06 trong worksheet; kế hoạch triển khai đề xuất','Owner and evidence handoff table',
        'Kết thúc bằng điều kiện rõ ràng để đóng milestone. Phúc bàn giao artifact, Nhật kiểm tra board, Hưng đo và tổng hợp; W4A16 vẫn là blocker đến khi phạm vi được duyệt.',50)
table(s,['Người','Việc tiếp theo','Bằng chứng đóng task'],[
    ['Phúc','Chuyển GGUF; convert W8A8 3B','Hash + conversion manifest/log'],
    ['Nhật','Phiên board idle; deploy tuần tự','OS/ZRAM snapshot + smoke đúng artifact'],
    ['Hưng','Prompt 256 token; lặp ≥5; TTFT callback','Raw logs + CSV + median/IQR'],
],[1.8,5.3,4.6],row_h=1.0,size=19)
text(s,.75,6.0,11.5,.65,'M1/M2 hiện là báo cáo tiến độ; chưa đủ tiêu chí nghiệm thu',23,RED)

claims.extend([
 {'slide':6,'claim':'budget_gib_at_4096','value':{'Q4_K_M':q4+.140625+1,'Q8_0':q8+.140625+1},'source':'p1/results/p1_03_memory_budget.json','status':'estimate_with_1_gib_os_runtime_assumption'},
 {'slide':6,'claim':'6_5_decimal_gb_to_gib','value':6_500_000_000/GIB,'source':'IEC conversion 2**30 bytes/GiB','status':'unit_conversion_not_approved_policy_change'},
 {'slide':7,'claim':'temperature_c_and_memtotal_gib','value':{'temperature_c':int(snapshot['thermal_millicelsius'])/1000,'memtotal_gib':total},'source':'results/m1_m2_20261209/board_snapshot.json','status':'live_snapshot'},
 {'slide':8,'claim':'rk3588_supported_dtypes','value':['w8a8','w8a8_g128','w8a8_g256','w8a8_g512'],'source':'Rockchip RKLLM SDK EN 1.3.1 pp.19–20','status':'direct_pdf_read_not_all_artifacts_tested'},
 {'slide':9,'claim':'calibration_sample_and_token_counts','value':{'samples':24,'vi':12,'en':12,'input_tokens_min':min(r['input_tokens'] for r in cal['records']),'input_tokens_max':max(r['input_tokens'] for r in cal['records'])},'source':'datasets/calibration_pilot_manifest.json','status':'generated_and_tokenized_with_pinned_revision'},
 {'slide':11,'claim':'experiment_levels_and_repetitions','value':'24/48/96; 4/6/8; >=5','source':'docs/m1_m2_progress_20261209.md','status':'proposed_design_not_observed_result'},
])
HERE.mkdir(parents=True,exist_ok=True)
prs.save(HERE/'SLM_M1_M2_Progress_20261209.pptx')
(HERE/'storyboard.json').write_text(json.dumps(story,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(HERE/'claim_ledger.json').write_text(json.dumps({'claims':claims,'primary_sources':[
 'p1/results/p1_01_gguf_3b_manifest.json','p1/results/p1_03_memory_budget.json',
 'setup/quantization/model_manifest.json','results/m1_m2_20261209/board_snapshot.json',
 'datasets/calibration_pilot_manifest.json',
 'https://github.com/airockchip/rknn-llm/blob/release-v1.3.1/doc/Rockchip_RKLLM_SDK_EN_1.3.1.pdf'],
 'external_media':[],'design_reference':'workspace slides_v0/build_pptx.py: Clean Academic Light, Segoe UI, teal/crimson palette',
 'evidence_rule':'All measured/manually reported values distinguished from theoretical assumptions and proposals'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(HERE/'presentation_script.md').write_text('# Kịch bản báo cáo M1–M2\n\nQuan hệ: nhóm nghiên cứu báo cáo kỹ thuật với giảng viên hướng dẫn.\n\n'+ '\n\n'.join(f'## Slide {x["slide"]} — {x["headline"]}\n\n{x["speaker_notes"]}\n\nThời lượng: {x["timing_seconds"]} giây. Nguồn: {x["source"]}' for x in story)+'\n',encoding='utf-8')
print(f'Built {len(prs.slides)} editable slides at {HERE}')
