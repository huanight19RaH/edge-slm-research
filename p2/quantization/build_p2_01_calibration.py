#!/usr/bin/env python3
"""
P2-01: Build a diverse, bilingual (VI/EN) RKLLM calibration dataset (64 samples)
for Qwen/Qwen2.5-3B-Instruct (pinned revision aa8e72537993ba99e69dfaafa59ed015b17504d1),
verify strict n-gram disjointness against both 60-question evaluation sets,
and emit p2/datasets/calibration_p2_v1.json + p2/results/p2_01_calibration_manifest.json.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import statistics
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
MODEL_ID = "Qwen/Qwen2.5-3B-Instruct"
PINNED_REVISION = "aa8e72537993ba99e69dfaafa59ed015b17504d1"
SEED = 42

TOKENIZER_REQUIRED_FILES = [
    "config.json",
    "generation_config.json",
    "tokenizer.json",
    "tokenizer_config.json",
    "vocab.json",
    "merges.txt",
]

# 64 original project-authored calibration items (32 VI + 32 EN),
# balanced across 4 task archetypes (16 each) and 16 domains.
# Longer passages are included in summarization and reasoning items so RKLLM
# calibration observes multi-length prefill activations alongside varied targets.
CALIBRATION_ITEMS: list[dict[str, str]] = [
    # --- 1. reasoning_analysis (16 items: 8 VI + 8 EN) ---
    {
        "id": "cal-p2-001",
        "language": "vi",
        "task_type": "reasoning_analysis",
        "domain": "embedded_systems",
        "prompt": (
            "Một hệ thống thu thập dữ liệu trên bo mạch nhúng ghi 4 cảm biến mỗi 250 mili-giây. "
            "Mỗi bản ghi gồm 8 byte dấu thời gian và 4 giá trị số thực 32-bit. Hãy tính từng bước "
            "tổng dung lượng dữ liệu thô tạo ra trong 2 giờ chạy liên tục theo đơn vị KiB."
        ),
        "target": (
            "Mỗi bản ghi có kích thước 8 + 4 * 4 = 24 byte. Tần suất lấy mẫu là 1000 / 250 = 4 bản ghi/giây, "
            "tức 96 byte/giây. Trong 2 giờ (7.200 giây), tổng dung lượng là 96 * 7200 = 691.200 byte, "
            "tương đương 691.200 / 1024 = 675 KiB."
        ),
    },
    {
        "id": "cal-p2-002",
        "language": "en",
        "task_type": "reasoning_analysis",
        "domain": "embedded_systems",
        "prompt": (
            "An offline sensor node samples 3 temperature channels at 2 Hz. Each sample packet takes 18 bytes "
            "including header and CRC. Calculate step by step how many MiB of raw telemetry accumulate over 24 hours."
        ),
        "target": (
            "At 2 Hz, the node generates 2 * 18 = 36 bytes per second. Over 24 hours (86,400 seconds), "
            "it produces 36 * 86,400 = 3,110,400 bytes, which equals 3,110,400 / (1024 * 1024) ≈ 2.966 MiB."
        ),
    },
    {
        "id": "cal-p2-003",
        "language": "vi",
        "task_type": "reasoning_analysis",
        "domain": "linux_memory",
        "prompt": (
            "Một mô hình ngôn ngữ có 28 lớp transformer, mỗi lớp có 4 KV head với kích thước head bằng 64. "
            "Nếu lưu KV cache ở định dạng FP16 (2 byte mỗi phần tử), mỗi token cần bao nhiêu KiB bộ nhớ?"
        ),
        "target": (
            "Mỗi token cần lưu 2 thành phần K và V, nên số byte/token = 2 * 28 * 4 * 64 * 2 = 28.672 byte. "
            "Chia cho 1024 ta được 28 KiB/token."
        ),
    },
    {
        "id": "cal-p2-004",
        "language": "en",
        "task_type": "reasoning_analysis",
        "domain": "linux_memory",
        "prompt": (
            "A server board has 7.74 GiB of usable RAM reported by Linux. The OS and background services occupy "
            "1.24 GiB before loading a model, and the quantized model file plus runtime scratch consume 3.85 GiB. "
            "How much headroom remains before reaching a 6.05 GiB operational ceiling?"
        ),
        "target": (
            "Total projected usage is 1.24 + 3.85 = 5.09 GiB. Compared with the 6.05 GiB ceiling, "
            "the remaining headroom is 6.05 - 5.09 = 0.96 GiB, and total usable RAM margin is 7.74 - 5.09 = 2.65 GiB."
        ),
    },
    {
        "id": "cal-p2-005",
        "language": "vi",
        "task_type": "reasoning_analysis",
        "domain": "storage_backup",
        "prompt": (
            "Một kho lưu trữ sao lưu 18 tệp nhật ký mỗi ngày, trung bình mỗi tệp 45 MiB trước khi nén. "
            "Thuật toán nén zstd đạt tỷ lệ nén 3:1. Sau 30 ngày, bộ bản sao chiếm khoảng bao nhiêu GiB?"
        ),
        "target": (
            "Tổng dung lượng trước nén mỗi ngày là 18 * 45 = 810 MiB, sau nén 3:1 còn 270 MiB/ngày. "
            "Trong 30 ngày cần 270 * 30 = 8.100 MiB, tương đương 8100 / 1024 ≈ 7.91 GiB."
        ),
    },
    {
        "id": "cal-p2-006",
        "language": "en",
        "task_type": "reasoning_analysis",
        "domain": "storage_backup",
        "prompt": (
            "A local archive transfers a 3.60 GiB model bundle over a 100 MiB/s wired link, followed by a "
            "SHA256 verification read at 450 MiB/s. Estimate the minimum total time in seconds for transfer and hashing."
        ),
        "target": (
            "3.60 GiB equals 3.60 * 1024 = 3,686.4 MiB. Transfer takes 3,686.4 / 100 = 36.864 seconds, "
            "and sequential hashing takes 3,686.4 / 450 ≈ 8.192 seconds. Minimum combined time is about 45.06 seconds."
        ),
    },
    {
        "id": "cal-p2-007",
        "language": "vi",
        "task_type": "reasoning_analysis",
        "domain": "energy_efficiency",
        "prompt": (
            "Một thiết bị biên tiêu thụ 2,4 W ở trạng thái nhàn rỗi và 7,2 W khi suy luận liên tục. "
            "Trong một chu kỳ 60 phút, thiết bị suy luận tổng cộng 15 phút và nhàn rỗi 45 phút. "
            "Tính năng lượng tiêu thụ trung bình trong giờ đó theo đơn vị Wh."
        ),
        "target": (
            "Thời gian suy luận là 15/60 = 0,25 giờ, tiêu thụ 7,2 * 0,25 = 1,80 Wh. "
            "Thời gian nhàn rỗi là 45/60 = 0,75 giờ, tiêu thụ 2,4 * 0,75 = 1,80 Wh. "
            "Tổng điện năng trong 1 giờ là 1,80 + 1,80 = 3,60 Wh."
        ),
    },
    {
        "id": "cal-p2-008",
        "language": "en",
        "task_type": "reasoning_analysis",
        "domain": "energy_efficiency",
        "prompt": (
            "A workshop runs two ventilation fans rated at 45 W each for 6 hours per weekday and 2 hours on Saturday, "
            "staying off on Sunday. How many kilowatt-hours (kWh) do the fans consume in one 7-day week?"
        ),
        "target": (
            "Combined fan power is 2 * 45 = 90 W (0.09 kW). Weekly operating hours are 5 * 6 + 2 = 32 hours. "
            "Total weekly energy is 0.09 * 32 = 2.88 kWh."
        ),
    },
    {
        "id": "cal-p2-009",
        "language": "vi",
        "task_type": "reasoning_analysis",
        "domain": "smart_agriculture",
        "prompt": (
            "Một hệ thống tưới nhỏ giọt cấp nước cho 12 luống rau, mỗi luống có 25 đầu nhỏ giọt lưu lượng 1,6 lít/giờ. "
            "Nếu bật van 20 phút vào buổi sáng và 15 phút vào buổi chiều, tổng lượng nước dùng trong một ngày là bao nhiêu lít?"
        ),
        "target": (
            "Tổng số đầu nhỏ giọt là 12 * 25 = 300 đầu, tổng lưu lượng 300 * 1,6 = 480 lít/giờ (8 lít/phút). "
            "Tổng thời gian tưới mỗi ngày là 20 + 15 = 35 phút, nên lượng nước tiêu thụ là 8 * 35 = 280 lít."
        ),
    },
    {
        "id": "cal-p2-010",
        "language": "en",
        "task_type": "reasoning_analysis",
        "domain": "urban_transport",
        "prompt": (
            "A shuttle route takes 18 minutes under light traffic and 27 minutes during peak hours. "
            "Out of 10 scheduled morning trips, 4 run in light traffic and 6 run during peak hours. "
            "What is the weighted average trip duration in minutes?"
        ),
        "target": (
            "Total trip time is 4 * 18 + 6 * 27 = 72 + 162 = 234 minutes across 10 trips. "
            "The weighted average duration is 234 / 10 = 23.4 minutes."
        ),
    },
    {
        "id": "cal-p2-011",
        "language": "vi",
        "task_type": "reasoning_analysis",
        "domain": "network_protocols",
        "prompt": (
            "Một gói tin ứng dụng dài 1.200 byte được chia qua đường truyền MTU 500 byte với phần header IP/TCP chiếm 40 byte mỗi phân mảnh. "
            "Mỗi phân mảnh mang tối đa bao nhiêu byte payload và cần ít nhất mấy phân mảnh để gửi hết 1.200 byte?"
        ),
        "target": (
            "Mỗi phân mảnh mang tối đa 500 - 40 = 460 byte payload. "
            "Với 1.200 byte dữ liệu, 2 phân mảnh chỉ chứa 920 byte nên cần ít nhất ceil(1200 / 460) = 3 phân mảnh."
        ),
    },
    {
        "id": "cal-p2-012",
        "language": "en",
        "task_type": "reasoning_analysis",
        "domain": "thermodynamics",
        "prompt": (
            "During a thermal benchmark, an SoC heats up from 46°C to 68°C over 55 seconds of sustained inference, "
            "then cools down at 0.35°C per second once idle. Approximately how long must the cooldown gate wait to return below 54°C?"
        ),
        "target": (
            "The temperature must drop by at least 68 - 54 = 14°C. At 0.35°C per second, "
            "the minimum cooldown time is 14 / 0.35 = 40 seconds."
        ),
    },
    {
        "id": "cal-p2-013",
        "language": "vi",
        "task_type": "reasoning_analysis",
        "domain": "metrology",
        "prompt": (
            "Một phòng đo thử nghiệm lặp lại 5 lần cho độ trễ token đầu (TTFT) là: 1,72 s; 1,68 s; 1,70 s; 1,95 s; và 1,69 s. "
            "Hãy xác định giá trị trung vị (median) và khoảng biến thiên (range) của mẫu đo này."
        ),
        "target": (
            "Sắp xếp tăng dần: 1,68; 1,69; 1,70; 1,72; 1,95. Giá trị ở vị trí giữa là trung vị 1,70 s. "
            "Khoảng biến thiên là 1,95 - 1,68 = 0,27 s."
        ),
    },
    {
        "id": "cal-p2-014",
        "language": "en",
        "task_type": "reasoning_analysis",
        "domain": "edge_deployment",
        "prompt": (
            "An NPU inference run generates 128 tokens. The first token arrives at 1.65 seconds, and the final token "
            "completes at 19.95 seconds. Compute the average inter-token decode throughput in tokens/second across the 127 inter-token intervals."
        ),
        "target": (
            "Decode duration across the 127 intervals after the first token is 19.95 - 1.65 = 18.30 seconds. "
            "Average inter-token throughput is 127 / 18.30 ≈ 6.94 tokens/s."
        ),
    },
    {
        "id": "cal-p2-015",
        "language": "vi",
        "task_type": "reasoning_analysis",
        "domain": "project_planning",
        "prompt": (
            "Một nhóm chạy kiểm thử 4 cấu hình mô hình, mỗi cấu hình gồm 1 lượt làm nóng 25 giây và 5 lượt đo 35 giây, "
            "cộng thêm trung bình 45 giây làm nguội trước mỗi lượt (kể cả làm nóng). Tổng thời gian tối thiểu cho cả 4 cấu hình là bao nhiêu phút?"
        ),
        "target": (
            "Mỗi cấu hình có 6 lượt với 6 lần chờ làm nguội: thời gian chạy = 25 + 5*35 = 200 giây; thời gian làm nguội = 6*45 = 270 giây, "
            "tổng 470 giây/cấu hình. Cho 4 cấu hình cần 4 * 470 = 1.880 giây ≈ 31,33 phút."
        ),
    },
    {
        "id": "cal-p2-016",
        "language": "en",
        "task_type": "reasoning_analysis",
        "domain": "manufacturing_qa",
        "prompt": (
            "A PCB assembly line inspects 400 boards per shift. In batch A, 98.5% pass on the first pass; "
            "of the failed boards, two-thirds are repaired and pass re-inspection. How many boards from batch A ship successfully?"
        ),
        "target": (
            "First-pass passes: 400 * 0.985 = 394 boards, leaving 6 failed boards. "
            "Repaired passes: (2/3) * 6 = 4 boards. Total shipped boards = 394 + 4 = 398."
        ),
    },

    # --- 2. technical_qa (16 items: 8 VI + 8 EN) ---
    {
        "id": "cal-p2-017",
        "language": "vi",
        "task_type": "technical_qa",
        "domain": "linux_memory",
        "prompt": (
            "Trong giám sát bộ nhớ Linux, sự khác nhau giữa Resident Set Size (RSS) của một tiến trình "
            "và mức RAM hệ thống đã dùng tính theo `MemTotal - MemAvailable` là gì?"
        ),
        "target": (
            "RSS chỉ đo các trang RAM vật lý đang ánh xạ vào không gian địa chỉ của riêng tiến trình đó "
            "(bao gồm phần bộ nhớ dùng chung). Ngược lại, `MemTotal - MemAvailable` phản ánh áp lực RAM toàn hệ thống "
            "gồm kernel, buffer, cache không thể thu hồi ngay và tất cả các tiến trình khác."
        ),
    },
    {
        "id": "cal-p2-018",
        "language": "en",
        "task_type": "technical_qa",
        "domain": "linux_memory",
        "prompt": (
            "Why should ZRAM disksize not be added directly to physical DRAM capacity when evaluating whether a model fits safely in 8 GB RAM?"
        ),
        "target": (
            "ZRAM stores compressed swap pages inside physical RAM rather than on an external disk. "
            "While compression saves space depending on data entropy, the compressed backing store still consumes DRAM, "
            "so adding ZRAM disksize on top of physical RAM double-counts memory capacity."
        ),
    },
    {
        "id": "cal-p2-019",
        "language": "vi",
        "task_type": "technical_qa",
        "domain": "edge_deployment",
        "prompt": (
            "Vì sao lượng tử hóa W8A8 trên NPU cần một tập dữ liệu hiệu chuẩn (calibration dataset) "
            "khác với lượng tử hóa chỉ nén trọng số như Q4_K_M trên CPU?"
        ),
        "target": (
            "W8A8 lượng tử hóa cả trọng số lẫn giá trị kích hoạt (activation) sang 8-bit số nguyên, "
            "nên cần chạy suy luận mẫu trên tập calibration để ước lượng phân bố và dải động (min/max, scale, zero-point) của activation. "
            "Trong khi đó, Q4_K_M chỉ nén tĩnh trọng số theo khối mà không cần thống kê activation trước."
        ),
    },
    {
        "id": "cal-p2-020",
        "language": "en",
        "task_type": "technical_qa",
        "domain": "edge_deployment",
        "prompt": (
            "What is the practical purpose of splitting LLM latency reporting into Time To First Token (TTFT) and decode throughput (tokens/s)?"
        ),
        "target": (
            "TTFT measures how long the user waits for the model to process the entire prompt (prefill phase) before output begins, "
            "which scales with prompt length and compute throughput. Decode throughput measures steady-state token generation speed, "
            "which is primarily constrained by memory bandwidth per generated token."
        ),
    },
    {
        "id": "cal-p2-021",
        "language": "vi",
        "task_type": "technical_qa",
        "domain": "storage_backup",
        "prompt": (
            "Khi lưu tệp chứng cứ JSON hoặc log dạng text qua Git giữa Windows và Linux, "
            "vì sao cần cấu hình `.gitattributes` giữ nguyên kết thúc dòng LF (`eol=lf`)?"
        ),
        "target": (
            "Nếu Git tự chuyển đổi LF sang CRLF khi checkout trên Windows, số byte và mã băm SHA256 của tệp sẽ thay đổi "
            "dù nội dung hiển thị giống nhau. Khóa `eol=lf` bảo đảm checksum tái lập đồng nhất trên cả hai hệ điều hành."
        ),
    },
    {
        "id": "cal-p2-022",
        "language": "en",
        "task_type": "technical_qa",
        "domain": "software_engineering",
        "prompt": (
            "Why is pinning an exact repository commit SHA preferable to referencing a mutable branch name like `main` in reproducible model manifests?"
        ),
        "target": (
            "A branch name moves whenever new commits or weight updates are pushed, so two runs at different times could fetch different files. "
            "A full commit SHA cryptographically identifies one immutable tree state, ensuring repeatable verification."
        ),
    },
    {
        "id": "cal-p2-023",
        "language": "vi",
        "task_type": "technical_qa",
        "domain": "embedded_systems",
        "prompt": (
            "Trong kiến trúc ARM big.LITTLE gồm nhân hiệu năng cao Cortex-A76 và nhân tiết kiệm điện Cortex-A55, "
            "việc gắn tiến trình vào toàn bộ 8 nhân ảnh hưởng gì tới độ ổn định xung nhịp và nhiệt độ?"
        ),
        "target": (
            "Chạy đồng thời cả 8 nhân tăng thông lượng song song cho tính toán ma trận nhưng sinh nhiệt nhanh hơn; "
            "khi nhiệt độ vượt ngưỡng điều tiết (thermal throttling), bộ điều phối xung (DVFS) có thể hạ tần số nhân A76, "
            "gây dao động tốc độ sinh token giữa các lượt đo nếu không kiểm soát làm nguội hoặc giới hạn xung."
        ),
    },
    {
        "id": "cal-p2-024",
        "language": "en",
        "task_type": "technical_qa",
        "domain": "network_protocols",
        "prompt": (
            "How does binding a local inference API to `127.0.0.1` instead of `0.0.0.0` improve security for an offline edge assistant?"
        ),
        "target": (
            "Binding to `127.0.0.1` restricts socket connections strictly to the local loopback interface on the same device, "
            "preventing other hosts on the local network from reaching the unauthenticated inference service."
        ),
    },
    {
        "id": "cal-p2-025",
        "language": "vi",
        "task_type": "technical_qa",
        "domain": "data_privacy",
        "prompt": (
            "Tại sao một ứng dụng AI chạy ngoại tuyến hoàn toàn vẫn cần cơ chế phân quyền tệp và kiểm soát nhật ký hội thoại?"
        ),
        "target": (
            "Chạy ngoại tuyến chỉ loại bỏ rủi ro rò rỉ qua mạng ra máy chủ ngoài, nhưng dữ liệu nhạy cảm lưu trong file log, "
            "bộ nhớ đệm hoặc lịch sử chat vẫn có thể bị đọc bởi tiến trình khác hoặc người dùng khác dùng chung thiết bị nếu không phân quyền."
        ),
    },
    {
        "id": "cal-p2-026",
        "language": "en",
        "task_type": "technical_qa",
        "domain": "metrology",
        "prompt": (
            "What is the difference between measurement repeatability and accuracy in hardware benchmarking?"
        ),
        "target": (
            "Repeatability reflects how closely repeated runs under identical conditions agree with each other (low dispersion), "
            "whereas accuracy reflects how close the measured value is to the true physical or semantic quantity without systematic bias."
        ),
    },
    {
        "id": "cal-p2-027",
        "language": "vi",
        "task_type": "technical_qa",
        "domain": "water_telemetry",
        "prompt": (
            "Khi một trạm đo mực nước bị mất kết nối trong 2 giờ, tại sao không nên điền giá trị `0` vào các ô dữ liệu thiếu?"
        ),
        "target": (
            "Giá trị `0` mang ý nghĩa vật lý là mực nước bằng 0 chứ không phải thiếu dữ liệu, làm sai lệch trung bình ngày, "
            "độ lệch chuẩn và tạo các bước nhảy giả khi tính tốc độ thay đổi mực nước. Cần đánh dấu rõ là `null` hoặc `NA`."
        ),
    },
    {
        "id": "cal-p2-028",
        "language": "en",
        "task_type": "technical_qa",
        "domain": "smart_agriculture",
        "prompt": (
            "Why should soil moisture sensors be calibrated separately for sandy soil and clay soil even when using the same probe model?"
        ),
        "target": (
            "Sandy and clay soils have different dielectric properties, pore geometry, and water retention characteristics, "
            "so the same raw electrical reading corresponds to different volumetric water contents in each soil type."
        ),
    },
    {
        "id": "cal-p2-029",
        "language": "vi",
        "task_type": "technical_qa",
        "domain": "thermodynamics",
        "prompt": (
            "Tản nhiệt thụ động bằng khối nhôm lớn khác với tản nhiệt chủ động có quạt ở điểm nào khi chạy tải kéo dài trên bo mạch nhúng?"
        ),
        "target": (
            "Khối nhôm lớn có nhiệt dung cao giúp trì hoãn thời gian tăng nhiệt lúc đầu, nhưng khi bão hòa nhiệt trong không khí tĩnh, "
            "nó tản nhiệt chậm hơn nhiều so với hệ thống có quạt cưỡng bức luồng khí liên tục qua các lá tản nhiệt."
        ),
    },
    {
        "id": "cal-p2-030",
        "language": "en",
        "task_type": "technical_qa",
        "domain": "environmental_monitoring",
        "prompt": (
            "Why do acoustic monitoring stations report percentile levels such as L10 and L90 alongside the 24-hour average decibel level?"
        ),
        "target": (
            "A 24-hour average smooths out short loud events and background shifts. Reporting L90 captures the persistent ambient floor "
            "while L10 highlights intermittent peak noise events, giving a fuller picture of acoustic exposure."
        ),
    },
    {
        "id": "cal-p2-031",
        "language": "vi",
        "task_type": "technical_qa",
        "domain": "manufacturing_qa",
        "prompt": (
            "Trong kiểm tra chất lượng phần cứng, vì sao không nên dùng chung một tập dữ liệu vừa để tinh chỉnh tham số vừa để đánh giá cuối cùng?"
        ),
        "target": (
            "Nếu dùng chung dữ liệu, các tham số bị khớp quá mức (overfit) vào đặc trưng riêng của tập kiểm tra, "
            "làm điểm đánh giá cao giả tạo và không phản ánh khả năng tổng quát hóa trên dữ liệu mới."
        ),
    },
    {
        "id": "cal-p2-032",
        "language": "en",
        "task_type": "technical_qa",
        "domain": "project_planning",
        "prompt": (
            "What risk arises if two experimental runs change both the inference backend and the quantization format at the same time?"
        ),
        "target": (
            "When two independent variables change simultaneously, observed differences in latency, RAM, or output quality are confounded "
            "and cannot be attributed solely to the hardware backend or solely to the quantization scheme."
        ),
    },

    # --- 3. summarization (16 items: 8 VI + 8 EN; varied short to medium-long contexts) ---
    {
        "id": "cal-p2-033",
        "language": "vi",
        "task_type": "summarization",
        "domain": "linux_memory",
        "prompt": (
            "Tóm tắt đoạn ghi chép kỹ thuật sau trong 1 đến 2 câu ngắn gọn:\n\n"
            "Trong đợt kiểm thử trên bo mạch 8 GB RAM, kỹ sư phát hiện giá trị `MemAvailable` giảm mạnh trước khi tiến trình suy luận bắt đầu "
            "vì một dịch vụ nền từ thử nghiệm trước vẫn giữ hơn 2 GB trong bộ nhớ. Sau khi kiểm tra danh sách tiến trình và nhật ký hệ thống, "
            "nhóm quyết định tách riêng phép đo khi máy thực sự nhàn rỗi khỏi phép đo khi có tải nền, đồng thời lưu ảnh chụp `free -b` và `zramctl` "
            "ngay trước mỗi lượt chạy để tránh gán nhầm phần bộ nhớ của dịch vụ khác cho mô hình ngôn ngữ."
        ),
        "target": (
            "Trong quá trình đo RAM trên bo mạch 8 GB, nhóm phát hiện dịch vụ nền cũ chiếm hơn 2 GB nên đã tách riêng trạng thái máy nhàn rỗi "
            "và lưu snapshot `free -b` cùng `zramctl` trước mỗi lượt chạy để tránh quy nhầm bộ nhớ cho mô hình."
        ),
    },
    {
        "id": "cal-p2-034",
        "language": "en",
        "task_type": "summarization",
        "domain": "linux_memory",
        "prompt": (
            "Summarize the following engineering note in one or two concise sentences:\n\n"
            "During host-side model conversion to a 3B integer format, peak resident memory reached nearly 14.7 GiB even when float16 loading "
            "was requested, because the CPU conversion backend automatically upcast tensors to float32 before quantization. To protect the host "
            "workstation from sudden freezes, the wrapper polls virtual memory every second and terminates the child process cleanly if available "
            "RAM drops below the configured safety threshold while logging every resource sample to a JSON receipt."
        ),
        "target": (
            "Host-side 3B conversion consumed nearly 14.7 GiB RSS due to automatic float32 upcasting on CPU, "
            "so a wrapper polls available memory every second to abort safely before exhaustion and logs all resource telemetry."
        ),
    },
    {
        "id": "cal-p2-035",
        "language": "vi",
        "task_type": "summarization",
        "domain": "edge_deployment",
        "prompt": (
            "Tóm tắt báo cáo hiện trường sau thành 2 câu súc tích:\n\n"
            "Khi triển khai ba biến thể lượng tử hóa 8-bit lên NPU của RK3588S, biến thể chuẩn W8A8 và biến thể phân nhóm W8A8_G256 đều nạp thành công "
            "và hoàn tất đủ 5 lượt suy luận lặp lại dưới ngưỡng nhiệt độ an toàn. Ngược lại, biến thể phân nhóm mịn hơn là W8A8_G128 dù chuyển đổi "
            "hoàn tất trên máy trạm x86_64 và khớp mã băm SHA256 sau khi chép sang bo mạch vẫn thất bại ở bước khởi tạo runtime với lỗi cấp phát vùng nhớ IOVA "
            "của trình điều khiển nhân. Nhóm ghi nhận đầy đủ bằng chứng lỗi cấp phát DMA và loại W8A8_G128 khỏi bảng so sánh hiệu năng hợp lệ."
        ),
        "target": (
            "Trên NPU RK3588S, cả W8A8 và W8A8_G256 đều nạp và chạy ổn định qua 5 lượt đo, trong khi W8A8_G128 thất bại ngay khi khởi tạo do lỗi cấp phát IOVA/DMA của driver. "
            "Nhóm đã lưu bằng chứng lỗi nhân và loại W8A8_G128 khỏi bảng so sánh hiệu năng."
        ),
    },
    {
        "id": "cal-p2-036",
        "language": "en",
        "task_type": "summarization",
        "domain": "edge_deployment",
        "prompt": (
            "Summarize this technical update in 1 to 2 sentences:\n\n"
            "An audit of the NPU benchmarking harness revealed that earlier runs validated only `/dev/dri/renderD129` as the RKNPU device node, "
            "causing valid runs that opened `/dev/dri/card1` to be flagged as incomplete. By inspecting sysfs driver bindings and kernel device aliases, "
            "engineers confirmed that both device nodes map to the exact same `fdab0000.npu` hardware block under the `rknpu` driver. "
            "The validator was subsequently updated to verify actual driver identity via sysfs rather than hardcoding a single node filename."
        ),
        "target": (
            "An audit showed that `/dev/dri/card1` and `/dev/dri/renderD129` resolve to the same `fdab0000.npu` RKNPU hardware via sysfs, "
            "prompting an update from hardcoded device node checks to driver-identity validation."
        ),
    },
    {
        "id": "cal-p2-037",
        "language": "vi",
        "task_type": "summarization",
        "domain": "smart_agriculture",
        "prompt": (
            "Tóm tắt đoạn ghi chú thực nghiệm nông nghiệp sau trong tối đa 2 câu:\n\n"
            "Trong mùa khô năm nay, trạm thử nghiệm lắp đặt cảm biến độ ẩm đất tại sáu ô trồng cải ngọt có cùng chế độ phân bón và ánh sáng. "
            "Ba ô đầu được tưới theo lịch cố định mỗi sáng, còn ba ô đối chứng chỉ kích hoạt van nhỏ giọt khi độ ẩm ở độ sâu 15 cm giảm xuống dưới 28%. "
            "Sau bốn tuần theo dõi, nhóm nhận thấy phương pháp tưới theo ngưỡng cảm biến giảm 26% tổng lượng nước tiêu thụ mà khối lượng thu hoạch trung bình "
            "vẫn tương đương nhóm tưới cố định, đồng thời hạn chế hiện tượng úng cục bộ sau những cơn mưa trái mùa."
        ),
        "target": (
            "Thử nghiệm trên sáu ô cải ngọt cho thấy tưới nhỏ giọt theo ngưỡng độ ẩm đất dưới 28% giúp tiết kiệm 26% lượng nước "
            "so với lịch cố định mà vẫn giữ sản lượng tương đương và tránh ngập úng khi có mưa trái mùa."
        ),
    },
    {
        "id": "cal-p2-038",
        "language": "en",
        "task_type": "summarization",
        "domain": "water_telemetry",
        "prompt": (
            "Summarize the hydrological monitoring report below in 1 to 2 sentences:\n\n"
            "Over a six-month pilot along three irrigation canals, battery-powered ultrasonic water-level gauges transmitted hourly readings "
            "to local microSD cards and a gateway unit. Because floating debris occasionally triggered brief spikes in raw distance measurements, "
            "the processing pipeline applied a five-point median filter before computing daily flow estimates. Whenever an operator replaced a mounting "
            "bracket or recalibrated a sensor offset, the event was stamped in a companion audit log so historical baseline trends remained comparable."
        ),
        "target": (
            "A six-month canal monitoring pilot logged hourly ultrasonic water levels locally and used a five-point median filter to remove debris spikes, "
            "while recording bracket or calibration changes in an audit log to keep historical trends comparable."
        ),
    },
    {
        "id": "cal-p2-039",
        "language": "vi",
        "task_type": "summarization",
        "domain": "urban_transport",
        "prompt": (
            "Hãy tóm tắt nội dung văn bản sau trong 2 câu:\n\n"
            "Sở giao thông thành phố triển khai hệ thống đếm lưu lượng phương tiện bằng camera gắn tại mười hai nút giao thông chính trong ba tháng. "
            "Thay vì gửi toàn bộ video về trung tâm gây nghẽn đường truyền, thiết bị xử lý ngay tại cột đèn và chỉ truyền bảng tổng hợp số lượt xe theo từng khung 5 phút. "
            "Dữ liệu tổng hợp cho phép điều chỉnh chu kỳ đèn xanh giờ cao điểm sáng sớm hơn 20 phút tại bốn tuyến cửa ngõ, qua đó rút ngắn thời gian chờ trung bình của xe buýt."
        ),
        "target": (
            "Thành phố triển khai camera xử lý tại biên ở mười hai nút giao thông, chỉ gửi số liệu tổng hợp mỗi 5 phút để tránh quá tải băng thông. "
            "Nhờ dữ liệu này, cơ quan điều hành đã dời chu kỳ đèn giờ cao điểm sớm hơn 20 phút ở bốn tuyến cửa ngõ và giảm thời gian chờ xe buýt."
        ),
    },
    {
        "id": "cal-p2-040",
        "language": "en",
        "task_type": "summarization",
        "domain": "energy_efficiency",
        "prompt": (
            "Summarize this facility energy audit in 1 to 2 sentences:\n\n"
            "Before retrofitting an older university laboratory building, facilities staff installed sub-meters on lighting, HVAC air handlers, "
            "and benchtop test equipment for four consecutive weeks. Analysis showed that air handlers running overnight in unoccupied rooms accounted "
            "for 41% of off-hours electrical draw. By adding occupancy-linked setback schedules and replacing fluorescent fixtures with dimmable LEDs, "
            "the department reduced baseline weekend consumption by more than one-third without affecting daytime research schedules."
        ),
        "target": (
            "Sub-metering a university lab revealed that overnight HVAC air handlers caused 41% of off-hours electricity use, "
            "leading to occupancy-based schedules and LED retrofits that cut weekend baseline power by over a third."
        ),
    },
    {
        "id": "cal-p2-041",
        "language": "vi",
        "task_type": "summarization",
        "domain": "data_privacy",
        "prompt": (
            "Tóm tắt đoạn hướng dẫn bảo mật cục bộ sau trong 1 đến 2 câu:\n\n"
            "Một phòng khám nha khoa quy mô nhỏ sử dụng trợ lý ngôn ngữ ngoại tuyến chạy trên máy trạm nội bộ để chuẩn hóa ghi chú hành chính. "
            "Do máy trạm được nhiều nhân viên tiếp tân dùng luân phiên theo ca, quản trị viên thiết lập tài khoản hệ điều hành riêng cho từng người, "
            "tắt tính năng lưu lịch sử câu hỏi vĩnh viễn và cấu hình xóa tự động các tệp tạm sau khi kết thúc phiên làm việc. "
            "Quy trình này bảo đảm dữ liệu bệnh nhân không bị rò rỉ ra Internet và cũng không bị truy cập chéo giữa các ca trực."
        ),
        "target": (
            "Phòng khám triển khai trợ lý AI ngoại tuyến trên máy trạm dùng chung bằng cách tách tài khoản theo từng nhân viên, "
            "tắt lưu lịch sử vĩnh viễn và tự động xóa tệp tạm cuối phiên để ngăn rò rỉ dữ liệu cả trên mạng lẫn giữa các ca trực."
        ),
    },
    {
        "id": "cal-p2-042",
        "language": "en",
        "task_type": "summarization",
        "domain": "software_engineering",
        "prompt": (
            "Summarize this release-engineering memo in 1 to 2 sentences:\n\n"
            "To prevent subtle differences between developer laptops and target edge boards, the team moved all dataset generation and schema validation "
            "into deterministic Python scripts backed by unit tests. Every generated JSON artifact is paired with a SHA256 manifest recording input revisions, "
            "tokenizer identifiers, and software versions. Whenever a schema check or hash check fails in continuous integration, the merge gate blocks "
            "downstream benchmarking until the provenance discrepancy is resolved."
        ),
        "target": (
            "The team standardized dataset generation and schema validation into deterministic tested scripts paired with SHA256 provenance manifests, "
            "blocking downstream benchmarking whenever hash or schema checks fail."
        ),
    },
    {
        "id": "cal-p2-043",
        "language": "vi",
        "task_type": "summarization",
        "domain": "environmental_monitoring",
        "prompt": (
            "Tóm tắt đoạn bản tin môi trường sau trong tối đa 2 câu:\n\n"
            "Từ đầu tháng Mười, mạng lưới cảm biến bụi mịn gồm hai mươi điểm đặt tại khu vực trường học và công viên đã hoạt động ổn định nhờ nguồn pin mặt trời kết hợp bộ lưu điện nhỏ. "
            "Mỗi ngày hai lần vào đầu giờ sáng và cuối giờ chiều, thiết bị hiệu chuẩn tự động bằng buồng không khí sạch tham chiếu để bù sai số độ ẩm cao. "
            "Bản đồ chất lượng không khí công khai trên bảng thông tin địa phương giúp phụ huynh chủ động điều chỉnh lịch hoạt động ngoài trời cho trẻ nhỏ vào những ngày nghịch nhiệt."
        ),
        "target": (
            "Mạng lưới hai mươi cảm biến bụi mịn dùng năng lượng mặt trời tại trường học và công viên tự động hiệu chuẩn hai lần mỗi ngày để bù ảnh hưởng độ ẩm, "
            "cung cấp dữ liệu kịp thời giúp phụ huynh sắp xếp hoạt động ngoài trời an toàn hơn."
        ),
    },
    {
        "id": "cal-p2-044",
        "language": "en",
        "task_type": "summarization",
        "domain": "manufacturing_qa",
        "prompt": (
            "Summarize this quality inspection report in 1 to 2 sentences:\n\n"
            "A small electronics manufacturer tracked thermal-paste application thickness across 1,200 heatsink assemblies over two weeks. "
            "When automated optical inspection flagged excessive squeeze-out on 7% of units from fixture #3, technicians discovered a worn alignment pin "
            "that tilted the stencil by half a millimeter. Replacing the pin restored uniform pad coverage and dropped rework rates below 0.5% within two shifts."
        ),
        "target": (
            "Optical inspection of 1,200 heatsink assemblies traced a 7% thermal-paste defect spike on fixture #3 to a worn alignment pin, "
            "whose replacement reduced rework below 0.5%."
        ),
    },
    {
        "id": "cal-p2-045",
        "language": "vi",
        "task_type": "summarization",
        "domain": "thermodynamics",
        "prompt": (
            "Tóm tắt văn bản kỹ thuật dài dưới đây trong 2 đến 3 câu, giữ đúng các số liệu chính:\n\n"
            "Để đánh giá hiện tượng giảm xung do nhiệt trên bo mạch Orange Pi 5 khi chạy mô hình ngôn ngữ 3B bằng cả 8 nhân CPU, "
            "nhóm nghiên cứu thực hiện hai loạt thử nghiệm đối chứng. Ở loạt đầu tiên chạy không giới hạn tần số mặc định, nhiệt độ SoC tăng nhanh từ 48°C lên 79°C "
            "chỉ sau chưa đầy bốn phút prefill liên tục, khiến governor buộc phải hạ xung cụm nhân hiệu năng cao Cortex-A76 từ 2.256 MHz xuống mức dao động không ổn định. "
            "Ở loạt thứ hai, nhóm áp dụng giới hạn xung tối đa tạm thời ở mức 1.200 MHz cho cả hai cụm nhân lớn và nhỏ, kết hợp cổng chờ làm nguội xuống dưới 55°C trước mỗi lượt đo. "
            "Kết quả cho thấy nhiệt độ đỉnh giữ ở mức 63,8°C với Q4_K_M và 66,5°C với Q8_0, đảm bảo hoàn tất đủ 5 lượt đo lặp lại mà không chạm ngưỡng cảnh báo 80°C; "
            "sau khi kết thúc đo, cấu hình xung gốc được khôi phục và kiểm tra lại bằng bản đọc sysfs độc lập."
        ),
        "target": (
            "Khi chạy 8 nhân CPU không giới hạn xung trên Orange Pi 5, nhiệt độ SoC tăng nhanh từ 48°C lên 79°C gây sụt xung không ổn định. "
            "Bằng cách giới hạn xung tạm thời ở 1.200 MHz và chờ nguội dưới 55°C trước mỗi lượt, nhóm giữ nhiệt đỉnh ở 63,8°C (Q4_K_M) và 66,5°C (Q8_0) "
            "qua đủ 5 lượt đo trước khi khôi phục cấu hình xung gốc."
        ),
    },
    {
        "id": "cal-p2-046",
        "language": "en",
        "task_type": "summarization",
        "domain": "project_planning",
        "prompt": (
            "Summarize the multi-paragraph project retrospective below in 2 to 3 sentences:\n\n"
            "During the first milestone review, the engineering group separated tasks that could be validated offline on a workstation "
            "from tasks requiring physical measurements on the target single-board computer. Theoretical memory-budget spreadsheets and tokenizer "
            "verification scripts were completed early on the host, allowing reviewers to catch a GiB-versus-GB unit discrepancy before any hardware run began. "
            "When board measurements later commenced, empirical system memory snapshots revealed that background desktop services occupied roughly 1.28 GiB, "
            "more than double the initial headless OS estimate of 0.55 GiB. Updating the workbook assumptions with live board telemetry rather than keeping "
            "uncalibrated guesses prevented downstream context-length experiments from overestimating available memory headroom."
        ),
        "target": (
            "Separating host preparation from board measurements allowed the team to catch a GiB-versus-GB unit mismatch early, "
            "while live board telemetry later showed desktop OS overhead was ~1.28 GiB rather than the initial 0.55 GiB headless estimate. "
            "Calibrating the memory workbook with empirical measurements prevented overestimating safe RAM headroom for later context-length tests."
        ),
    },
    {
        "id": "cal-p2-047",
        "language": "vi",
        "task_type": "summarization",
        "domain": "metrology",
        "prompt": (
            "Tóm tắt đoạn mô tả giao thức đo sau trong 1 đến 2 câu:\n\n"
            "Nhằm so sánh công bằng tốc độ suy luận giữa runtime CPU và runtime NPU, bộ đo được thiết kế ghi lại dấu thời gian riêng cho từng token callback. "
            "Thay vì gộp thời gian nạp trọng số mô hình vào độ trễ phản hồi người dùng, chỉ số TTFT chỉ tính từ thời điểm gửi yêu cầu suy luận đến khi nhận token đầu tiên, "
            "còn tốc độ decode được tính trên đúng 127 khoảng thời gian giữa 128 token sinh ra. Mọi tệp sự kiện thô đều được giữ nguyên vẹn để kiểm tra lại độc lập sau thực nghiệm."
        ),
        "target": (
            "Giao thức đo ghi timestamp cho từng token callback để tách biệt thời gian nạp model khỏi TTFT và tính tốc độ decode trên 127 khoảng giữa 128 token, "
            "đồng thời lưu toàn bộ raw event log phục vụ kiểm chứng độc lập."
        ),
    },
    {
        "id": "cal-p2-048",
        "language": "en",
        "task_type": "summarization",
        "domain": "network_protocols",
        "prompt": (
            "Summarize the following technical brief in 1 to 2 sentences:\n\n"
            "Field deployments in remote clinics often experience intermittent cellular connectivity, making cloud-dependent assistants unreliable during consultations. "
            "By packaging a quantized 3B language model with a local HTTP server bound strictly to loopback and a lightweight web interface served from static files, "
            "clinical staff retain instant access to document drafting and triage checklists without external internet requests. Periodic integrity checks verify that "
            "neither model weights nor prompt logs leave the local solid-state drive."
        ),
        "target": (
            "Pairing a quantized 3B model with a loopback-only local server and static web UI enables remote clinics to draft documents and checklists reliably offline, "
            "with periodic checks ensuring weights and logs remain on local storage."
        ),
    },

    # --- 4. structured_instruction (16 items: 8 VI + 8 EN) ---
    {
        "id": "cal-p2-049",
        "language": "vi",
        "task_type": "structured_instruction",
        "domain": "edge_deployment",
        "prompt": (
            "Liệt kê đúng 3 kiểm tra bắt buộc trước khi chạy benchmark NPU trên bo mạch biên. "
            "Mỗi mục bắt đầu bằng dấu `- ` và dài tối đa 15 từ."
        ),
        "target": (
            "- Kiểm tra SHA256 tệp `.rkllm` khớp manifest sau khi chép lên bo mạch.\n"
            "- Xác minh nút thiết bị thuộc driver `rknpu` thực chứ không fallback CPU.\n"
            "- Đo `MemAvailable` và nhiệt độ SoC đạt ngưỡng an toàn trước khi chạy."
        ),
    },
    {
        "id": "cal-p2-050",
        "language": "en",
        "task_type": "structured_instruction",
        "domain": "edge_deployment",
        "prompt": (
            "Return a valid JSON object with exactly three keys: `platform`, `supported_dtypes`, and `unsupported_note`, "
            "summarizing RKLLM SDK v1.3.1 compatibility on RK3588S."
        ),
        "target": (
            '{\n'
            '  "platform": "rk3588",\n'
            '  "supported_dtypes": ["w8a8", "w8a8_g128", "w8a8_g256", "w8a8_g512"],\n'
            '  "unsupported_note": "w4a16 and w4a16_g* are not supported on RK3588/RK3588S in SDK v1.3.1."\n'
            '}'
        ),
    },
    {
        "id": "cal-p2-051",
        "language": "vi",
        "task_type": "structured_instruction",
        "domain": "linux_memory",
        "prompt": (
            "Trình bày một bảng Markdown gồm 2 cột (`Thành phần`, `Vai trò`) giải thích ngắn gọn 3 vùng bộ nhớ khi chạy SLM trên Linux: "
            "`Model Weights`, `KV Cache`, và `Runtime Scratch`."
        ),
        "target": (
            "| Thành phần | Vai trò |\n"
            "| :--- | :--- |\n"
            "| `Model Weights` | Lưu trữ trọng số đã lượng tử hóa của mô hình ngôn ngữ |\n"
            "| `KV Cache` | Lưu khóa và giá trị attention theo độ dài ngữ cảnh hiện tại |\n"
            "| `Runtime Scratch` | Bộ nhớ tạm cho phép toán tensor và bộ đệm thực thi |"
        ),
    },
    {
        "id": "cal-p2-052",
        "language": "en",
        "task_type": "structured_instruction",
        "domain": "linux_memory",
        "prompt": (
            "Write a numbered 4-step checklist for safely configuring a 4 GiB LZ4 ZRAM swap device on Linux ARM64. "
            "Keep each step to a single concise sentence."
        ),
        "target": (
            "1. Inspect existing memory and ZRAM state with `free -h` and `zramctl`.\n"
            "2. Load the `zram` kernel module and disable any active `/dev/zram0` swap.\n"
            "3. Set `comp_algorithm` to `lz4` and `disksize` to `4G` via sysfs.\n"
            "4. Format `/dev/zram0` with `mkswap` and activate it at priority 100 using `swapon`."
        ),
    },
    {
        "id": "cal-p2-053",
        "language": "vi",
        "task_type": "structured_instruction",
        "domain": "storage_backup",
        "prompt": (
            "Trích xuất thông tin từ mô tả sau thành định dạng `Khóa: Giá trị` trên 4 dòng riêng biệt: "
            "\"Gói kiểm thử phiên bản 2.1 chạy trên bo mạch Orange Pi 5 dùng SSD NVMe dung lượng 256 GB, kiểm tra định kỳ mỗi Chủ nhật.\""
        ),
        "target": (
            "Phiên bản: 2.1\n"
            "Phần cứng: Orange Pi 5\n"
            "Lưu trữ: SSD NVMe 256 GB\n"
            "Lịch kiểm tra: Mỗi Chủ nhật"
        ),
    },
    {
        "id": "cal-p2-054",
        "language": "en",
        "task_type": "structured_instruction",
        "domain": "software_engineering",
        "prompt": (
            "Produce a JSON array containing 2 objects, each with keys `format` and `backend`, "
            "representing the CPU GGUF baseline (`Q4_K_M`) and the NPU RKLLM baseline (`W8A8`)."
        ),
        "target": (
            '[\n'
            '  {"format": "Q4_K_M", "backend": "cpu_llamacpp"},\n'
            '  {"format": "W8A8", "backend": "npu_rkllm"}\n'
            ']'
        ),
    },
    {
        "id": "cal-p2-055",
        "language": "vi",
        "task_type": "structured_instruction",
        "domain": "project_planning",
        "prompt": (
            "Viết đúng 2 câu khẳng định phân biệt phạm vi giữa Phase 2 và Phase 3 trong dự án SLM ngoại tuyến: "
            "câu thứ nhất nói về Phase 2, câu thứ hai nói về Phase 3."
        ),
        "target": (
            "Phase 2 tập trung chuẩn bị tập hiệu chuẩn, chuyển đổi mô hình sang định dạng RKLLM tương thích và đo benchmark cơ sở trên NPU. "
            "Phase 3 mở rộng khảo sát độ dài ngữ cảnh 512 đến 4096 token và chấm điểm chất lượng câu trả lời trên bộ 60 câu hỏi phân tầng."
        ),
    },
    {
        "id": "cal-p2-056",
        "language": "en",
        "task_type": "structured_instruction",
        "domain": "data_privacy",
        "prompt": (
            "Provide a 3-bullet security policy for local LLM chat logs. Each bullet must start with `- **` and include a bold title."
        ),
        "target": (
            "- **Access Restriction:** Store conversation logs in user-private directories with `0600` file permissions.\n"
            "- **Secret Redaction:** Strip API tokens, passwords, and personal identifiers before writing diagnostic logs.\n"
            "- **Retention Window:** Automatically purge temporary session traces once offline verification completes."
        ),
    },
    {
        "id": "cal-p2-057",
        "language": "vi",
        "task_type": "structured_instruction",
        "domain": "embedded_systems",
        "prompt": (
            "Chuyển thông số cấu hình sau thành khối YAML hợp lệ với gốc `device`: "
            "tên bo mạch là `Orange Pi 5`, SoC là `RK3588S`, dung lượng RAM vật lý là `8 GiB`, số nhân NPU là `3`."
        ),
        "target": (
            "device:\n"
            "  board: Orange Pi 5\n"
            "  soc: RK3588S\n"
            "  ram_gib: 8\n"
            "  npu_cores: 3"
        ),
    },
    {
        "id": "cal-p2-058",
        "language": "en",
        "task_type": "structured_instruction",
        "domain": "metrology",
        "prompt": (
            "Format the following benchmark observation into a single CSV header line and one data row with columns "
            "`config,ttft_s,decode_tps,peak_rss_gib`: configuration NPU_W8A8 achieved 1.699 s TTFT, 6.969 tok/s decode, and 3.103 GiB peak RSS."
        ),
        "target": (
            "config,ttft_s,decode_tps,peak_rss_gib\n"
            "NPU_W8A8,1.699,6.969,3.103"
        ),
    },
    {
        "id": "cal-p2-059",
        "language": "vi",
        "task_type": "structured_instruction",
        "domain": "smart_agriculture",
        "prompt": (
            "Hãy viết một thông báo cảnh báo ngắn đúng 3 dòng cho nông dân khi cảm biến ghi nhận độ ẩm đất dưới 22% và nhiệt độ không khí trên 36°C: "
            "dòng 1 là tiêu đề `[CẢNH BÁO]`, dòng 2 là thông số đo, dòng 3 là hành động khuyến nghị."
        ),
        "target": (
            "[CẢNH BÁO] Khô hạn cục bộ tại khu vực cảm biến B2\n"
            "Thông số: Độ ẩm đất 20,5% (< 22%) | Nhiệt độ không khí 37,2°C (> 36°C)\n"
            "Khuyến nghị: Kích hoạt van tưới nhỏ giọt 20 phút ngay trong buổi chiều mát."
        ),
    },
    {
        "id": "cal-p2-060",
        "language": "en",
        "task_type": "structured_instruction",
        "domain": "water_telemetry",
        "prompt": (
            "Output only a valid JSON object summarizing a water-station calibration event with keys "
            "`station_id` (`CANAL-03`), `offset_cm` (`-1.5`), and `status` (`VERIFIED`). Do not include markdown fences."
        ),
        "target": '{"station_id": "CANAL-03", "offset_cm": -1.5, "status": "VERIFIED"}',
    },
    {
        "id": "cal-p2-061",
        "language": "vi",
        "task_type": "structured_instruction",
        "domain": "urban_transport",
        "prompt": (
            "Phân loại 3 tuyến xe buýt sau theo độ trễ trung vị (`Ổn định` nếu <= 3 phút, `Cần tối ưu` nếu > 3 phút) "
            "dưới dạng danh sách đánh số `1.`, `2.`, `3.`: Tuyến A (2,1 phút), Tuyến B (4,8 phút), Tuyến C (1,5 phút)."
        ),
        "target": (
            "1. Tuyến A (2,1 phút): Ổn định\n"
            "2. Tuyến B (4,8 phút): Cần tối ưu\n"
            "3. Tuyến C (1,5 phút): Ổn định"
        ),
    },
    {
        "id": "cal-p2-062",
        "language": "en",
        "task_type": "structured_instruction",
        "domain": "environmental_monitoring",
        "prompt": (
            "Create a 2-row Markdown table comparing `PM2.5` (measured in `ug/m3`, threshold `25`) and "
            "`Noise_L10` (measured in `dBA`, threshold `65`). Columns: `Metric`, `Unit`, `Alert_Threshold`."
        ),
        "target": (
            "| Metric | Unit | Alert_Threshold |\n"
            "| :--- | :--- | :---: |\n"
            "| PM2.5 | ug/m3 | 25 |\n"
            "| Noise_L10 | dBA | 65 |"
        ),
    },
    {
        "id": "cal-p2-063",
        "language": "vi",
        "task_type": "structured_instruction",
        "domain": "manufacturing_qa",
        "prompt": (
            "Viết một quy trình kiểm tra bo mạch sau khi hàn gồm đúng 3 bước đánh số `(1)`, `(2)`, `(3)`, "
            "nêu rõ kiểm tra trực quan, kiểm tra nguồn ngắn mạch và nạp firmware kiểm thử."
        ),
        "target": (
            "(1) Kiểm tra trực quan các mối hàn dưới kính hiển vi để phát hiện cầu thiếc hoặc thiếu chân linh kiện.\n"
            "(2) Đo trở kháng giữa đường nguồn chính và mass bằng đồng hồ vạn năng để bảo đảm không ngắn mạch trước khi cấp điện.\n"
            "(3) Cấp nguồn giới hạn dòng và nạp firmware kiểm thử tự động để xác nhận các cổng giao tiếp hoạt động đúng."
        ),
    },
    {
        "id": "cal-p2-064",
        "language": "en",
        "task_type": "structured_instruction",
        "domain": "thermodynamics",
        "prompt": (
            "Summarize thermal test states into exactly two lines starting with `PASS:` and `STOP:`, "
            "indicating that SoC temperature below 75°C passes while 80°C or higher triggers an immediate thermal stop."
        ),
        "target": (
            "PASS: Continue benchmark iteration when SoC temperature stays strictly below 75°C (cooldown gate <= 55°C).\n"
            "STOP: Abort run immediately if SoC temperature reaches or exceeds 80°C to protect hardware stability."
        ),
    },
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def word_ngrams(text: str, n: int) -> set[tuple[str, ...]]:
    words = re.findall(r"\w+", text.casefold())
    if len(words) < n:
        return set()
    return {tuple(words[i : i + n]) for i in range(len(words) - n + 1)}


def resolve_tokenizer_source(repo_root: Path, tokenizer_dir: str | None) -> tuple[str, Path | None]:
    if tokenizer_dir:
        p = Path(tokenizer_dir).resolve()
        if not p.exists():
            raise FileNotFoundError(f"Specified --tokenizer-dir not found: {p}")
        return str(p), p

    sibling_p0_dir = repo_root.parent / "results" / "p0_04_hf_check"
    if sibling_p0_dir.exists() and all((sibling_p0_dir / f).exists() for f in TOKENIZER_REQUIRED_FILES):
        return str(sibling_p0_dir), sibling_p0_dir

    return MODEL_ID, None


def verify_tokenizer_files(local_dir: Path | None, repo_root: Path) -> dict[str, Any]:
    manifest_path = repo_root / "setup" / "quantization" / "model_manifest.json"
    expected_files = json.loads(manifest_path.read_text(encoding="utf-8"))["primary_model"]["files_sha256"]
    if local_dir is None:
        return {"verified_locally": False, "source": f"{MODEL_ID}@{PINNED_REVISION}"}

    verified: dict[str, Any] = {}
    for fname in TOKENIZER_REQUIRED_FILES:
        fpath = local_dir / fname
        actual_bytes = fpath.stat().st_size
        actual_sha = sha256_file(fpath)
        exp = expected_files[fname]
        if actual_bytes != exp["bytes"] or actual_sha != exp["sha256"]:
            raise ValueError(
                f"Tokenizer file mismatch for {fname}: expected ({exp['bytes']}, {exp['sha256']}), "
                f"got ({actual_bytes}, {actual_sha})"
            )
        verified[fname] = {"bytes": actual_bytes, "sha256": actual_sha, "verified": True}
    return {"verified_locally": True, "local_dir": str(local_dir), "files": verified}


def check_evaluation_disjointness(
    cal_rows: list[dict[str, str]],
    eval_paths: list[Path],
    ngram_sizes: tuple[int, ...] = (6, 10),
) -> dict[str, Any]:
    checked_files: list[dict[str, Any]] = []
    overlaps: list[dict[str, Any]] = []

    for eval_path in eval_paths:
        if not eval_path.exists():
            raise FileNotFoundError(f"Missing evaluation dataset: {eval_path}")
        eval_items = [
            json.loads(line)
            for line in eval_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        checked_files.append(
            {
                "path": str(eval_path.relative_to(REPO_ROOT)),
                "item_count": len(eval_items),
                "sha256": sha256_file(eval_path),
            }
        )

        for n in ngram_sizes:
            for idx, cal in enumerate(cal_rows):
                cal_norm = re.sub(r"\s+", " ", cal["raw_prompt"].casefold()).strip()
                cal_grams = word_ngrams(cal["raw_prompt"], n) | word_ngrams(cal["target"], n)
                for item in eval_items:
                    eval_prompt = item.get("prompt", "")
                    eval_ref = str(item.get("reference_answer", ""))
                    if cal_norm == re.sub(r"\s+", " ", eval_prompt.casefold()).strip():
                        overlaps.append({"cal_index": idx, "eval_file": eval_path.name, "eval_id": item["id"], "type": "exact_prompt"})
                    eval_grams = word_ngrams(eval_prompt, n) | word_ngrams(eval_ref, n)
                    shared = cal_grams & eval_grams
                    if shared:
                        overlaps.append(
                            {
                                "cal_index": idx,
                                "eval_file": eval_path.name,
                                "eval_id": item["id"],
                                "ngram_size": n,
                                "shared_sample": " ".join(next(iter(shared))),
                            }
                        )

    if overlaps:
        raise ValueError(f"Detected overlap with evaluation datasets: {overlaps[:5]}")

    return {
        "status": "PASSED_ZERO_NGRAM_OVERLAP",
        "ngram_sizes_checked": list(ngram_sizes),
        "fields_checked": ["prompt", "target", "reference_answer"],
        "evaluation_files": checked_files,
        "overlap_count": 0,
        "note": (
            "Zero contiguous 6-word or 10-word overlap and zero exact-match overlap across all 120 evaluation items "
            "(60 bilingual + 60 English-only); all 64 samples are original project-authored CC0-1.0 material."
        ),
    }


def summarize_tokens(values: list[int]) -> dict[str, float | int]:
    ordered = sorted(values)
    n = len(ordered)
    return {
        "min": ordered[0],
        "p25": ordered[n // 4],
        "median": round(statistics.median(ordered), 2),
        "mean": round(statistics.mean(ordered), 2),
        "p75": ordered[(3 * n) // 4],
        "max": ordered[-1],
        "total": sum(ordered),
    }


def build_calibration(
    repo_root: Path = REPO_ROOT,
    tokenizer_dir: str | None = None,
    out_dataset: Path | None = None,
    out_manifest: Path | None = None,
) -> dict[str, Any]:
    from transformers import AutoTokenizer

    src, local_dir = resolve_tokenizer_source(repo_root, tokenizer_dir)
    tok_verify = verify_tokenizer_files(local_dir, repo_root)
    load_kwargs = {"local_files_only": True} if local_dir is not None else {"revision": PINNED_REVISION}
    tokenizer = AutoTokenizer.from_pretrained(src, **load_kwargs)

    rkllm_rows: list[dict[str, str]] = []
    audit_rows: list[dict[str, str]] = []
    records: list[dict[str, Any]] = []

    for item in CALIBRATION_ITEMS:
        rendered_input = tokenizer.apply_chat_template(
            [{"role": "user", "content": item["prompt"]}],
            tokenize=False,
            add_generation_prompt=True,
        )
        in_tokens = len(tokenizer.encode(rendered_input, add_special_tokens=False))
        tgt_tokens = len(tokenizer.encode(item["target"], add_special_tokens=False))
        rkllm_rows.append({"input": rendered_input, "target": item["target"]})
        audit_rows.append({"raw_prompt": item["prompt"], "target": item["target"]})
        records.append(
            {
                "id": item["id"],
                "language": item["language"],
                "task_type": item["task_type"],
                "domain": item["domain"],
                "input_tokens": in_tokens,
                "target_tokens": tgt_tokens,
                "source": "original project-authored text (P2-01), 2026-12-09",
                "license": "CC0-1.0",
            }
        )

    eval_paths = [
        repo_root / "datasets" / "evaluation_dataset.jsonl",
        repo_root / "datasets" / "evaluation_dataset_en.jsonl",
    ]
    disjoint_audit = check_evaluation_disjointness(audit_rows, eval_paths)

    dataset_path = out_dataset or (repo_root / "p2" / "datasets" / "calibration_p2_v1.json")
    manifest_path = out_manifest or (repo_root / "p2" / "results" / "p2_01_calibration_manifest.json")
    dataset_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)

    dataset_path.write_text(json.dumps(rkllm_rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    dataset_sha = sha256_file(dataset_path)
    dataset_bytes = dataset_path.stat().st_size

    pilot_manifest_path = repo_root / "datasets" / "calibration_pilot_manifest.json"
    pilot_ref: dict[str, Any] = {}
    if pilot_manifest_path.exists():
        pilot_data = json.loads(pilot_manifest_path.read_text(encoding="utf-8"))
        pilot_ref = {
            "path": "datasets/calibration_pilot_v1.json",
            "sample_count": pilot_data.get("sample_count"),
            "sha256": pilot_data.get("sha256"),
            "status": pilot_data.get("status"),
            "expansion_notes": (
                "Expanded from 24-sample short pilot (generic 1-sentence targets) to 64 diverse samples "
                "across 4 task archetypes and 16 domains with task-specific target responses and broader token lengths."
            ),
        }

    chat_template_str = getattr(tokenizer, "chat_template", "") or ""
    manifest = {
        "manifest_version": "1.0.0",
        "task_id": "P2-01",
        "owner": "Phúc",
        "collaborator": "Hưng",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "version": "p2-v1",
        "status": "READY_FOR_RKLLM_CALIBRATION",
        "seed": SEED,
        "dataset_file": str(dataset_path.relative_to(repo_root)),
        "dataset_bytes": dataset_bytes,
        "dataset_sha256": dataset_sha,
        "format": "RKLLM SDK v1.3.1 JSON list [{'input': ..., 'target': ...}] (pp. 19-20)",
        "sample_count": len(rkllm_rows),
        "distribution": {
            "by_language": dict(Counter(r["language"] for r in records)),
            "by_task_type": dict(Counter(r["task_type"] for r in records)),
            "by_domain": dict(Counter(r["domain"] for r in records)),
            "domain_count": len({r["domain"] for r in records}),
        },
        "token_statistics": {
            "input_tokens": summarize_tokens([r["input_tokens"] for r in records]),
            "target_tokens": summarize_tokens([r["target_tokens"] for r in records]),
        },
        "tokenizer_config": {
            "model_repo_id": MODEL_ID,
            "model_revision": PINNED_REVISION,
            "tokenizer_class": type(tokenizer).__name__,
            "vocab_size": tokenizer.vocab_size,
            "eos_token": tokenizer.eos_token,
            "eos_token_id": tokenizer.eos_token_id,
            "pad_token": tokenizer.pad_token,
            "pad_token_id": tokenizer.pad_token_id,
            "add_generation_prompt": True,
            "chat_template_sha256": hashlib.sha256(chat_template_str.encode("utf-8")).hexdigest(),
            "verification": tok_verify,
        },
        "calibration_parameters": {
            "rkllm_toolkit_version": "1.3.1",
            "target_platform": "rk3588",
            "quantized_algorithm": "normal",
            "recommended_dtypes": ["w8a8", "w8a8_g256"],
            "max_context": 2048,
            "hybrid_rate": 0.0,
        },
        "evaluation_disjointness_audit": disjoint_audit,
        "pilot_v1_reference": pilot_ref,
        "records": records,
    }

    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="Build P2-01 RKLLM calibration dataset and manifest.")
    parser.add_argument("--tokenizer-dir", default=None, help="Optional local HF tokenizer directory.")
    parser.add_argument("--out-dataset", default=None, help="Output JSON path (default: p2/datasets/calibration_p2_v1.json).")
    parser.add_argument("--out-manifest", default=None, help="Output manifest JSON path.")
    args = parser.parse_args()

    manifest = build_calibration(
        repo_root=REPO_ROOT,
        tokenizer_dir=args.tokenizer_dir,
        out_dataset=Path(args.out_dataset) if args.out_dataset else None,
        out_manifest=Path(args.out_manifest) if args.out_manifest else None,
    )
    print(
        f"Built {manifest['dataset_file']} ({manifest['sample_count']} samples, "
        f"sha256={manifest['dataset_sha256'][:12]}..., "
        f"overlap={manifest['evaluation_disjointness_audit']['overlap_count']})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
