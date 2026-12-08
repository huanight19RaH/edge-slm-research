#!/usr/bin/env python3
"""
P1-03: 8GB RAM Memory Budget Model & Workbook Generator for Orange Pi 5 (RK3588S).
Computes Weights + KV Cache + OS Idle + Runtime Scratch in consistent GiB (IEC, 2^30)
and provides explicit conversion to GB (SI, 10^9) for proposal threshold reconciliation.
Outputs:
  - results/p1_03_memory_budget.xlsx (live Excel formulas)
  - results/p1_03_memory_budget.csv
  - results/p1_03_memory_budget.json
"""

import argparse
import csv
import json
import xml.sax.saxutils as saxutils
import zipfile
from datetime import datetime, timezone
from pathlib import Path

GIB = 1024 ** 3
GB_SI = 1000 ** 3
MIB = 1024 ** 2


def bytes_to_gib(b: int) -> float:
    return b / GIB


def bytes_to_gb_si(b: int) -> float:
    return b / GB_SI


def kv_bytes_per_token(num_layers: int, num_kv_heads: int, head_dim: int, kv_bytes_per_elem: int) -> int:
    # 2 tensors (K and V) per layer
    return 2 * num_layers * num_kv_heads * head_dim * kv_bytes_per_elem


def build_xlsx(output_path: Path, params: dict, rows: list[dict]) -> None:
    """Create a multi-sheet .xlsx workbook with live Excel formulas using standard library only."""
    # Sheet 1: Assumptions & Unit Reconciliation
    # Sheet 2: Memory Budget (GiB & GB)
    # Sheet 3: Empirical Calibration Log (P1-04 / P1-06)

    def col_letter(idx: int) -> str:
        s = ""
        while idx > 0:
            idx, rem = divmod(idx - 1, 26)
            s = chr(65 + rem) + s
        return s

    def cell_xml(ref: str, val, style: int = 0, formula: str | None = None) -> str:
        if formula is not None:
            f_esc = saxutils.escape(formula)
            if isinstance(val, (int, float)):
                return f'<c r="{ref}" s="{style}"><f>{f_esc}</f><v>{val}</v></c>'
            return f'<c r="{ref}" t="str" s="{style}"><f>{f_esc}</f><v>{saxutils.escape(str(val))}</v></c>'
        if isinstance(val, (int, float)):
            return f'<c r="{ref}" s="{style}"><v>{val}</v></c>'
        return f'<c r="{ref}" t="inlineStr" s="{style}"><is><t>{saxutils.escape(str(val))}</t></is></c>'

    def make_sheet_xml(sheet_rows: list[list[tuple]], col_widths: list[float]) -> str:
        cols_xml = "<cols>" + "".join(
            f'<col min="{i}" max="{i}" width="{w}" customWidth="1"/>' for i, w in enumerate(col_widths, 1)
        ) + "</cols>"
        rows_xml = []
        for r_idx, row_cells in enumerate(sheet_rows, 1):
            c_xml = []
            for c_idx, cell_spec in enumerate(row_cells, 1):
                if cell_spec is None:
                    continue
                ref = f"{col_letter(c_idx)}{r_idx}"
                if len(cell_spec) == 2:
                    val, style = cell_spec
                    formula = None
                else:
                    val, style, formula = cell_spec
                c_xml.append(cell_xml(ref, val, style=style, formula=formula))
            rows_xml.append(f'<row r="{r_idx}">{"".join(c_xml)}</row>')
        return (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            f"{cols_xml}<sheetData>{''.join(rows_xml)}</sheetData>"
            "</worksheet>"
        )

    # Styles: 0=normal, 1=title bold, 2=header bold, 3=number 4 dec, 4=number 2 dec, 5=integer
    styles_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<numFmts count="3">'
        '<numFmt numFmtId="164" formatCode="0.0000"/>'
        '<numFmt numFmtId="165" formatCode="0.00"/>'
        '<numFmt numFmtId="166" formatCode="#,##0"/>'
        '</numFmts>'
        '<fonts count="2">'
        '<font><sz val="11"/><name val="Calibri"/></font>'
        '<font><b/><sz val="11"/><name val="Calibri"/></font>'
        '</fonts>'
        '<fills count="3">'
        '<fill><patternFill patternType="none"/></fill>'
        '<fill><patternFill patternType="gray125"/></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FFE8EEF5"/></patternFill></fill>'
        '</fills>'
        '<borders count="2">'
        '<border><left/><right/><top/><bottom/><diagonal/></border>'
        '<border><left style="thin"/><right style="thin"/><top style="thin"/><bottom style="thin"/></border>'
        '</borders>'
        '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
        '<cellXfs count="6">'
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
        '<xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0"/>'
        '<xf numFmtId="0" fontId="1" fillId="2" borderId="1" xfId="0"/>'
        '<xf numFmtId="164" fontId="0" fillId="0" borderId="1" xfId="0"/>'
        '<xf numFmtId="165" fontId="0" fillId="0" borderId="1" xfId="0"/>'
        '<xf numFmtId="166" fontId="0" fillId="0" borderId="1" xfId="0"/>'
        '</cellXfs>'
        '</styleSheet>'
    )

    # Sheet 1: Assumptions & Parameters
    s1_rows = [
        [("P1-03: MÔ HÌNH NGÂN SÁCH BỘ NHỚ (8GB RAM) — ORANGE PI 5 (RK3588S)", 1)],
        [("Chuẩn đơn vị nhất quán: GiB (1 GiB = 1024^3 bytes = 1,073,741,824 bytes); đối chiếu GB (SI, 10^9 bytes)", 0)],
        [],
        [("Tham số Hệ thống & Ngưỡng An toàn", 2), ("Giá trị", 2), ("Đơn vị", 2), ("Nguồn / Trạng thái", 2)],
        [("RAM vật lý Orange Pi 5", 0), (8.0, 4), ("GiB (8 GB)", 0), ("Thông số phần cứng LPDDR4X", 0)],
        [("Usable RAM dự kiến (OS nhìn thấy)", 0), (params["usable_ram_gib"], 3), ("GiB", 0), ("Giả định (~7.6 GiB); chờ Nhật đo free -b ở P1-02", 0)],
        [("Trần đề cương (6.5 GB SI -> quy đổi GiB)", 0), (round(6.5 * GB_SI / GIB, 4), 3, "=6.5*1000^3/1024^3"), ("GiB", 0), ("Ngưỡng nghiêm ngặt: 6.5 GB = 6.0536 GiB", 0)],
        [("Trần đề cương (6.5 GiB IEC -> quy đổi GB)", 0), (6.5, 3), ("GiB", 0), ("Ngưỡng IEC: 6.5 GiB = 6.9793 GB (dư ~1.1 GiB so với 7.6 GiB)", 0)],
        [("Trần mở rộng đề cương (6.8 GB SI -> GiB)", 0), (round(6.8 * GB_SI / GIB, 4), 3, "=6.8*1000^3/1024^3"), ("GiB", 0), ("Ngưỡng 6.8 GB = 6.3330 GiB", 0)],
        [("OS nền Headless (Armbian/Ubuntu)", 0), (params["os_idle_gib"], 3), ("GiB", 0), ("Giả định baseline; chờ Nhật đo free -b ở P1-02", 0)],
        [("Runtime + Compute Scratch (llama.cpp)", 0), (params["runtime_overhead_gib"], 3), ("GiB", 0), ("Giả định baseline (context/compute buffer); hiệu chỉnh ở P1-04/P1-06", 0)],
        [],
        [("Thông số Kiến trúc Mô hình & Weights", 2), ("Giá trị", 2), ("Đơn vị", 2), ("Ghi chú", 2)],
        [("Model chính", 0), ("Qwen/Qwen2.5-3B-Instruct", 0), ("-", 0), ("Revision aa8e72537993ba99e69dfaafa59ed015b17504d1", 0)],
        [("Số lớp (num_hidden_layers)", 0), (params["layers"], 5), ("layers", 0), ("config.json", 0)],
        [("Số KV heads (num_key_value_heads)", 0), (params["kv_heads"], 5), ("heads", 0), ("GQA 16 Q / 2 KV", 0)],
        [("Head dim", 0), (params["head_dim"], 5), ("dim", 0), ("hidden_size 2048 / 16", 0)],
        [("KV Cache FP16 mỗi token", 0), (params["kv_bytes_fp16"], 5, "=2*B15*B16*B17*2"), ("bytes/tok", 0), ("36,864 bytes/tok = 36 KiB/tok", 0)],
        [("KV Cache Q8_0 mỗi token", 0), (params["kv_bytes_q8"], 5, "=2*B15*B16*B17*1"), ("bytes/tok", 0), ("18,432 bytes/tok = 18 KiB/tok (tùy chọn P3/P4)", 0)],
        [("Weights GGUF Q4_K_M", 0), (params["weights_gib"]["Q4_K_M"], 3), ("GiB", 0), (params["weights_source"]["Q4_K_M"], 0)],
        [("Weights GGUF Q8_0", 0), (params["weights_gib"]["Q8_0"], 3), ("GiB", 0), (params["weights_source"]["Q8_0"], 0)],
        [("Weights GGUF F16 (tham chiếu)", 0), (params["weights_gib"]["F16"], 3), ("GiB", 0), (params["weights_source"]["F16"], 0)],
    ]

    # Sheet 2: Budget Matrix
    s2_header = [
        ("Mô hình", 2), ("Định dạng Weights", 2), ("KV Precision", 2),
        ("Weights (GiB)", 2), ("Layers", 2), ("KV Heads", 2), ("Head Dim", 2),
        ("Context (tokens)", 2), ("KV Cache (GiB)", 2), ("OS Idle (GiB)", 2),
        ("Runtime Scratch (GiB)", 2), ("Tổng RAM (GiB)", 2), ("Tổng RAM (GB SI)", 2),
        ("Headroom vs 7.6 GiB", 2), ("Đánh giá vs 6.5 GB (6.0536 GiB)", 2), ("Đánh giá vs 6.5 GiB", 2),
    ]
    s2_rows = [
        [("BẢNG DỰ TOÁN NGÂN SÁCH BỘ NHỚ THEO CONTEXT & QUANTIZATION (ĐƠN VỊ CHUẨN: GiB)", 1)],
        [("Công thức KV Cache (GiB) = (2 * Layers * KV_Heads * Head_Dim * Bytes_per_Elem * Context) / 1024^3", 0)],
        [],
        s2_header,
    ]
    for idx, r in enumerate(rows):
        row_num = 5 + idx
        kv_bytes_elem = 2 if r["kv_precision"] == "FP16" else 1
        kv_formula = f"=(2*E{row_num}*F{row_num}*G{row_num}*{kv_bytes_elem}*H{row_num})/1024^3"
        os_formula = "='Assumptions'!B10"
        rt_formula = "='Assumptions'!B11"
        tot_gib_formula = f"=D{row_num}+I{row_num}+J{row_num}+K{row_num}"
        tot_gb_formula = f"=L{row_num}*1024^3/1000^3"
        headroom_formula = f"='Assumptions'!B6-L{row_num}"
        eval_si_formula = f'=IF(L{row_num}<=\'Assumptions\'!B7,"PASS","OVER_6.5GB_SI")'
        eval_iec_formula = f'=IF(L{row_num}<=\'Assumptions\'!B8,"PASS","OVER_6.5GiB")'
        s2_rows.append([
            (r["model"], 0),
            (r["quant"], 0),
            (r["kv_precision"], 0),
            (r["weights_gib"], 3),
            (r["layers"], 5),
            (r["kv_heads"], 5),
            (r["head_dim"], 5),
            (r["context"], 5),
            (round(r["kv_gib"], 4), 3, kv_formula),
            (params["os_idle_gib"], 3, os_formula),
            (params["runtime_overhead_gib"], 3, rt_formula),
            (round(r["total_gib"], 4), 3, tot_gib_formula),
            (round(r["total_gb_si"], 4), 3, tot_gb_formula),
            (round(r["headroom_7_6_gib"], 4), 3, headroom_formula),
            (r["status_6_5_gb_si"], 0, eval_si_formula),
            (r["status_6_5_gib_iec"], 0, eval_iec_formula),
        ])

    # Sheet 3: Empirical Calibration Template (for P1-04 / P1-06)
    row_lookup = {(r["quant"], r["kv_precision"], r["context"]): round(r["total_gib"], 4) for r in rows}
    s3_rows = [
        [("NHẬT KÝ ĐỐI CHIẾU THỰC NGHIỆM (NHẬT & HƯNG ĐIỀN TẠI P1-02 / P1-04 / P1-06)", 1)],
        [("Điền kết quả đo thực tế trên Orange Pi 5 để hiệu chỉnh Runtime Scratch Overhead & kiểm chứng sai lệch dự toán.", 0)],
        [],
        [
            ("Quant", 2), ("Context", 2), ("Threads", 2),
            ("Dự toán Tổng (GiB)", 2), ("OS Idle Đo (GiB)", 2), ("Peak RSS Đo (GiB)", 2),
            ("Available RAM Min (GiB)", 2), ("ZRAM Used (GiB)", 2), ("Sai lệch vs Dự toán (GiB)", 2),
            ("Trạng thái OOM / Ghi chú", 2),
        ],
        [("Q4_K_M", 0), (2048, 5), ("4x A76", 0), (row_lookup[("Q4_K_M", "FP16", 2048)], 3, "='Memory Budget'!L7"), (0, 3), (0, 3), (0, 3), (0, 3), (0, 3, "=F5-D5"), ("Chờ P1-04/P1-05", 0)],
        [("Q4_K_M", 0), (4096, 5), ("4x A76", 0), (row_lookup[("Q4_K_M", "FP16", 4096)], 3, "='Memory Budget'!L8"), (0, 3), (0, 3), (0, 3), (0, 3), (0, 3, "=F6-D6"), ("Chờ P1-04/P1-05", 0)],
        [("Q8_0", 0), (2048, 5), ("4x A76", 0), (row_lookup[("Q8_0", "FP16", 2048)], 3, "='Memory Budget'!L13"), (0, 3), (0, 3), (0, 3), (0, 3), (0, 3, "=F7-D7"), ("Chờ P1-04/P1-05", 0)],
        [("Q8_0", 0), (4096, 5), ("4x A76", 0), (row_lookup[("Q8_0", "FP16", 4096)], 3, "='Memory Budget'!L14"), (0, 3), (0, 3), (0, 3), (0, 3), (0, 3, "=F8-D8"), ("Chờ P1-04/P1-05", 0)],
    ]

    s1_xml = make_sheet_xml(s1_rows, [38, 16, 16, 52])
    s2_xml = make_sheet_xml(s2_rows, [24, 16, 13, 14, 9, 10, 10, 15, 14, 13, 20, 15, 16, 18, 28, 20])
    s3_xml = make_sheet_xml(s3_rows, [12, 10, 12, 18, 18, 18, 22, 16, 22, 28])

    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '<Override PartName="/xl/worksheets/sheet2.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '<Override PartName="/xl/worksheets/sheet3.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '</Types>'
    )
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        '</Relationships>'
    )
    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        '<sheets>'
        '<sheet name="Assumptions" sheetId="1" r:id="rId1"/>'
        '<sheet name="Memory Budget" sheetId="2" r:id="rId2"/>'
        '<sheet name="Calibration Log" sheetId="3" r:id="rId3"/>'
        '</sheets>'
        '</workbook>'
    )
    wb_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet2.xml"/>'
        '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet3.xml"/>'
        '<Relationship Id="rId4" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        '</Relationships>'
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("xl/workbook.xml", workbook_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", wb_rels)
        zf.writestr("xl/styles.xml", styles_xml)
        zf.writestr("xl/worksheets/sheet1.xml", s1_xml)
        zf.writestr("xl/worksheets/sheet2.xml", s2_xml)
        zf.writestr("xl/worksheets/sheet3.xml", s3_xml)


def main() -> int:
    parser = argparse.ArgumentParser(description="P1-03: Build 8GB Memory Budget model & workbook.")
    parser.add_argument("--usable-ram-gib", type=float, default=7.60, help="Estimated Linux usable RAM on 8GB Orange Pi 5 (GiB).")
    parser.add_argument("--os-idle-gib", type=float, default=0.55, help="Estimated headless OS idle RAM (GiB).")
    parser.add_argument("--runtime-overhead-gib", type=float, default=0.45, help="Estimated llama.cpp compute scratch & runtime overhead (GiB).")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    model_manifest = json.loads((root / "quantization" / "model_manifest.json").read_text(encoding="utf-8"))
    arch = model_manifest["primary_model"]["architecture"]

    p1_01_path = root / "results" / "p1_01_gguf_3b_manifest.json"
    weights_gib = {}
    weights_bytes = {}
    weights_source = {}
    if p1_01_path.exists():
        p1_01 = json.loads(p1_01_path.read_text(encoding="utf-8"))
        for q in ["Q4_K_M", "Q8_0", "F16"]:
            b = p1_01["artifacts"][q]["bytes"]
            weights_bytes[q] = b
            weights_gib[q] = round(bytes_to_gib(b), 4)
            weights_source[q] = f"Measured from P1-01 ({b:,} bytes)"
    else:
        raise FileNotFoundError(f"Expected P1-01 manifest at {p1_01_path} before building Memory Budget.")

    layers = arch["num_hidden_layers"]
    kv_heads = arch["num_key_value_heads"]
    head_dim = arch["head_dim"]
    contexts = [512, 1024, 2048, 4096, 8192, 16384]

    ceiling_6_5_gb_si_in_gib = 6.5 * GB_SI / GIB  # 6.0536 GiB
    ceiling_6_5_gib_iec = 6.5                       # 6.5000 GiB (6.9793 GB SI)

    rows = []
    configs = [
        ("Q4_K_M", "FP16"),
        ("Q8_0", "FP16"),
        ("Q4_K_M", "Q8_0"),
        ("Q8_0", "Q8_0"),
    ]
    for q_name, kv_prec in configs:
        kv_elem_bytes = 2 if kv_prec == "FP16" else 1
        b_per_tok = kv_bytes_per_token(layers, kv_heads, head_dim, kv_elem_bytes)
        w_gib = bytes_to_gib(weights_bytes[q_name])
        for ctx in contexts:
            kv_gib = bytes_to_gib(b_per_tok * ctx)
            total_gib = w_gib + kv_gib + args.os_idle_gib + args.runtime_overhead_gib
            total_gb_si = total_gib * GIB / GB_SI
            headroom = args.usable_ram_gib - total_gib
            rows.append({
                "model": model_manifest["primary_model"]["repo_id"],
                "quant": q_name,
                "kv_precision": kv_prec,
                "weights_bytes": weights_bytes[q_name],
                "weights_gib": round(w_gib, 4),
                "layers": layers,
                "kv_heads": kv_heads,
                "head_dim": head_dim,
                "context": ctx,
                "kv_bytes_per_token": b_per_tok,
                "kv_gib": round(kv_gib, 4),
                "os_idle_gib": args.os_idle_gib,
                "runtime_overhead_gib": args.runtime_overhead_gib,
                "total_gib": round(total_gib, 4),
                "total_gb_si": round(total_gb_si, 4),
                "headroom_7_6_gib": round(headroom, 4),
                "status_6_5_gb_si": "PASS" if total_gib <= ceiling_6_5_gb_si_in_gib else "OVER_6.5GB_SI",
                "status_6_5_gib_iec": "PASS" if total_gib <= ceiling_6_5_gib_iec else "OVER_6.5GiB",
            })

    out_dir = root / "results"
    json_path = out_dir / "p1_03_memory_budget.json"
    csv_path = out_dir / "p1_03_memory_budget.csv"
    xlsx_path = out_dir / "p1_03_memory_budget.xlsx"

    payload = {
        "task_id": "P1-03",
        "owner": "Phúc",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "unit_standard": "GiB (IEC, 1024^3 bytes) primary; GB (SI, 10^9 bytes) shown for proposal reconciliation",
        "assumptions": {
            "physical_ram_gib": 8.0,
            "usable_ram_gib": args.usable_ram_gib,
            "usable_ram_status": "ASSUMPTION_PENDING_P1_02",
            "os_idle_gib": args.os_idle_gib,
            "os_idle_status": "ASSUMPTION_PENDING_P1_02",
            "runtime_overhead_gib": args.runtime_overhead_gib,
            "runtime_overhead_status": "ASSUMPTION_PENDING_P1_04_P1_06",
            "safety_ceilings": {
                "proposal_6_5_gb_si_as_gib": round(ceiling_6_5_gb_si_in_gib, 4),
                "proposal_6_8_gb_si_as_gib": round(6.8 * GB_SI / GIB, 4),
                "proposal_6_5_gib_iec_as_gb_si": round(6.5 * GIB / GB_SI, 4),
            },
        },
        "weights_measured_from_p1_01": {
            k: {
                "bytes": weights_bytes[k],
                "gib": weights_gib[k],
                "gb_si": round(bytes_to_gb_si(weights_bytes[k]), 4),
            }
            for k in ["F16", "Q8_0", "Q4_K_M"]
        },
        "budget_rows": rows,
    }
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    params = {
        "usable_ram_gib": args.usable_ram_gib,
        "os_idle_gib": args.os_idle_gib,
        "runtime_overhead_gib": args.runtime_overhead_gib,
        "layers": layers,
        "kv_heads": kv_heads,
        "head_dim": head_dim,
        "kv_bytes_fp16": kv_bytes_per_token(layers, kv_heads, head_dim, 2),
        "kv_bytes_q8": kv_bytes_per_token(layers, kv_heads, head_dim, 1),
        "weights_gib": weights_gib,
        "weights_source": weights_source,
    }
    build_xlsx(xlsx_path, params, rows)
    print(f"P1-03 Memory Budget generated:\n  {xlsx_path}\n  {csv_path}\n  {json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
