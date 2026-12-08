"""Reproducible original bilingual pilot; no evaluation text is used to generate it."""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REVISION = 'aa8e72537993ba99e69dfaafa59ed015b17504d1'
# Original explanatory material, authored for this project. These are not
# benchmark answers or scraped passages. Expand after a measured sensitivity study.
PASSAGES = [
('vi','storage','Một thư viện lưu bản sao tài liệu ở hai ổ đĩa riêng. Mỗi tối, người quản lý so sánh danh sách tệp và mã kiểm tra để phát hiện bản sao bị hỏng. Bản sao lưu cần được thử khôi phục định kỳ; việc chỉ nhìn thấy tên tệp chưa chứng minh dữ liệu còn đọc được.'),
('en','storage','A workshop records sensor readings in append-only files. Each file includes the instrument identifier, sampling interval, and measurement unit. A checksum can detect accidental changes during transfer, but it cannot prove that a sensor was calibrated correctly. The team therefore stores calibration records separately.'),
('vi','agriculture','Một vườn rau chia thành hai khu có loại đất khác nhau. Người chăm sóc ghi độ ẩm trước khi tưới và kiểm tra lại sau một giờ. Lượng nước nên điều chỉnh theo đất và thời tiết, thay vì dùng cùng một lịch cho mọi khu. Các thay đổi phải được ghi lại để so sánh.'),
('en','agriculture','A community garden compares two watering schedules on similar plots. Volunteers record rainfall and soil moisture before watering. The same crop and planting date reduce avoidable differences. A single healthy plant is not sufficient evidence that a schedule works better across the entire garden.'),
('vi','energy','Trong một phòng học, đèn và quạt được tắt khi không có người sử dụng. Nhóm khảo sát ghi công suất từng thiết bị và số giờ hoạt động. Điện năng bằng công suất nhân thời gian, nhưng số đo trên nhãn chỉ là tham khảo. Muốn đánh giá tiết kiệm cần đo trong các ngày có điều kiện tương đương.'),
('en','energy','A small office measures electricity use before replacing its lighting. Staff record occupied hours because a holiday week is not comparable to a normal week. Energy is reported in kilowatt-hours, while instantaneous power is reported in watts. Keeping the units distinct prevents misleading savings estimates.'),
('vi','transport','Một tuyến xe buýt có thời gian đi thay đổi theo giờ cao điểm. Để lập lịch đáng tin cậy, người điều phối ghi thời gian xuất phát, thời gian đến và số điểm dừng. Giá trị trung vị mô tả chuyến đi điển hình, còn các chuyến chậm bất thường cần được giữ trong dữ liệu để đánh giá độ tin cậy.'),
('en','transport','A bicycle delivery service compares two routes over several working days. Riders log departure time, arrival time, and weather. A shorter route can still take longer if junction delays dominate. Route selection should consider the distribution of travel times rather than only the fastest recorded trip.'),
('vi','water','Một nhóm tình nguyện theo dõi mực nước ở con kênh gần trường. Thước đo được đặt tại vị trí cố định và ảnh chụp luôn có dấu thời gian. Khi đổi thiết bị, nhóm ghi thời điểm thay đổi để tránh nhầm sai lệch dụng cụ với thay đổi thật của mực nước.'),
('en','water','A reservoir team records the water level at the same reference point each morning. They note maintenance events and heavy rain. Missing readings remain explicitly marked as missing. Replacing them with zero would suggest an empty reservoir and would distort both charts and daily change calculations.'),
('vi','education','Sinh viên ôn tập bằng cách tự giải thích khái niệm rồi kiểm tra lại với giáo trình. Những câu trả lời sai được ghi thành câu hỏi ngắn cho buổi học tiếp theo. Thời gian học được chia thành nhiều buổi để quan sát mức nhớ lâu, thay vì chỉ kiểm tra ngay sau khi đọc.'),
('en','education','A teacher pilots a short retrieval exercise at the beginning of class. Students answer without consulting notes, then discuss the reasoning. The exercise is intended to identify misunderstandings rather than rank students. Later assessments are needed before claiming that the intervention improved long-term retention.'),
('vi','software','Một ứng dụng ghi nhật ký lỗi với mã phiên chạy và phiên bản phần mềm. Nhờ đó, người phát triển có thể đối chiếu lỗi với thay đổi cụ thể. Nhật ký không nên chứa mật khẩu hay nội dung riêng tư. Khi sửa lỗi, cần kiểm tra tình huống từng gây lỗi và các chức năng liên quan.'),
('en','software','A release process builds software from a recorded source revision. The resulting package is tested in a clean environment before deployment. Version labels help communication, while content hashes identify exact bytes. Neither a successful build nor a familiar filename alone demonstrates correct application behavior.'),
('vi','measurement','Một cân điện tử hiển thị đến một phần mười gam nhưng độ chính xác thực tế còn phụ thuộc hiệu chuẩn. Nhóm thử cân cùng một vật nhiều lần và ghi điều kiện môi trường. Độ phân giải của màn hình không đồng nghĩa với sai số nhỏ. Báo cáo cần tách độ lặp lại khỏi độ chính xác.'),
('en','measurement','A laboratory measures the same sample repeatedly using one instrument. Repeated values estimate short-term variation, but a consistent offset may remain undetected. A reference standard helps assess that offset. The report records both the measurement procedure and the uncertainty instead of presenting excessive decimal places.'),
('vi','privacy','Một máy tính cục bộ có thể xử lý ghi chú mà không gửi nội dung lên máy chủ. Tuy nhiên, quyền truy cập tệp và nhật ký vẫn phải được quản lý. Hoạt động ngoại tuyến không tự bảo đảm mọi dữ liệu đều an toàn. Người dùng cần biết tệp nào được lưu và cách xóa khi không còn sử dụng.'),
('en','privacy','An offline assistant processes documents on a local computer. The operator still needs access controls, a retention policy, and a clear way to remove stored conversations. Offline execution reduces dependence on a remote service, but it does not automatically protect files from other users of the same machine.'),
('vi','manufacturing','Một xưởng kiểm tra sản phẩm ở đầu và cuối mỗi ca. Người vận hành ghi mã lô, máy sử dụng và nguyên nhân loại bỏ. Khi tỷ lệ lỗi tăng, nhóm đối chiếu thời điểm bảo trì và nguyên liệu. Sự trùng hợp về thời gian là gợi ý để điều tra, chưa đủ kết luận nguyên nhân.'),
('en','manufacturing','A repair shop tracks the time spent on inspection, repair, and final testing separately. A change that shortens inspection may increase the number of repeat repairs. The team therefore evaluates total turnaround time together with the rate of returned items before adopting the new procedure.'),
('vi','environment','Một trạm thời tiết ghi nhiệt độ trong bóng râm tại cùng độ cao mỗi ngày. Khi trạm được di chuyển gần tường, nhóm đánh dấu thay đổi vị trí trong hồ sơ. Dữ liệu trước và sau khi di chuyển cần được xem xét thận trọng vì môi trường đo đã thay đổi.'),
('en','environment','A neighborhood monitors outdoor noise at fixed times and locations. Volunteers record unusual events such as construction work. A daily average can hide brief loud peaks, so the summary includes both typical levels and exceptional events. Comparisons use the same instrument settings and observation duration.'),
('vi','planning','Một nhóm dự án chia nhiệm vụ thành phần có thể kiểm chứng và phần cần thiết bị chuyên dụng. Các tài liệu chuẩn bị có thể hoàn thành trước, nhưng kết quả chạy trên máy khác không thay thế kiểm thử tại thiết bị mục tiêu. Mỗi kết luận phải đi kèm bằng chứng phù hợp với phạm vi của nó.'),
('en','planning','A research team separates preparation work from experiments that require shared equipment. They record dependencies and define what evidence closes each task. A simulation can validate the data pipeline, while a device measurement tests actual performance. The report labels these evidence types separately so readers can judge readiness.'),
]


def grams(text, n=10):
    words = re.findall(r'\w+', text.casefold())
    return {tuple(words[i:i+n]) for i in range(len(words)-n+1)}


def build(tokenizer):
    rows, records = [], []
    for i, (lang, domain, text) in enumerate(PASSAGES, 1):
        instruction = ('Giải thích ý chính của ghi chú sau bằng một câu:\n' if lang == 'vi'
                       else 'Explain the central point of this note in one sentence:\n') + text
        # A disjoint reconstruction task, not an evaluation reference answer.
        answer = ('Ghi chú nhấn mạnh việc ghi điều kiện và kiểm chứng trước khi kết luận.'
                  if lang == 'vi' else 'The note emphasizes recording conditions and verifying evidence before drawing conclusions.')
        rendered = tokenizer.apply_chat_template([{'role':'user','content':instruction}], tokenize=False, add_generation_prompt=True)
        rows.append({'input': rendered, 'target': answer})
        records.append({'id':f'cal-pilot-{i:03}', 'language':lang, 'domain':domain,
                        'input_tokens':len(tokenizer.encode(rendered, add_special_tokens=False)),
                        'target_tokens':len(tokenizer.encode(answer, add_special_tokens=False)),
                        'source':'original project-authored passage, 2026-12-09', 'license':'CC0-1.0'})
    overlaps = []
    for path in sorted((ROOT/'datasets').glob('evaluation_dataset*.jsonl')):
        eval_items = [json.loads(l) for l in path.read_text(encoding='utf-8').splitlines() if l.strip()]
        for index, row in enumerate(rows):
            for item in eval_items:
                if grams(row['input']) & grams(item['prompt']):
                    overlaps.append([index, path.name, item['id']])
    if overlaps:
        raise ValueError(f'10-word overlap with evaluation prompts: {overlaps}')
    out = ROOT/'datasets/calibration_pilot_v1.json'
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    manifest = {'version':'pilot-v1', 'task':'P2-01', 'sample_count':len(rows),
                'status':'PILOT_READY_NOT_QUALITY_VALIDATED', 'seed':42,
                'model':'Qwen/Qwen2.5-3B-Instruct', 'revision':REVISION,
                'format':'RKLLM SDK 1.3.1 JSON input/target list, pp.19–20',
                'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),
                'evaluation_overlap_check':'No shared normalized contiguous 10-word sequence in either evaluation prompt set; not a semantic leakage proof',
                'records':records, 'limitations':['24 short samples; not representative of all activation distributions',
                'No conversion or quality experiment performed with this pilot yet',
                'Generic one-sentence targets; compare with richer targets before final study']}
    (ROOT/'datasets/calibration_pilot_manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n',encoding='utf-8')
    return manifest


if __name__ == '__main__':
    from transformers import AutoTokenizer
    tokenizer = AutoTokenizer.from_pretrained('Qwen/Qwen2.5-3B-Instruct', revision=REVISION)
    print(json.dumps(build(tokenizer), ensure_ascii=True, indent=2))
