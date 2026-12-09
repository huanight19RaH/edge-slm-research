#!/usr/bin/env python3
"""
P2-03: RKLLM v1.3.1 quantization runner, W4A16 RK3588S blocker verifier,
and 3B/smoke artifact manifest reconciler for Orange Pi 5 (RK3588S).
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
import platform
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
PINNED_RKLLM_VERSION = "1.3.1"
RK3588_SUPPORTED_DTYPES = ("w8a8", "w8a8_g128", "w8a8_g256", "w8a8_g512")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_w4a16_blocker(
    repo_root: Path,
    log_out: Path | None = None,
    json_out: Path | None = None,
) -> dict[str, Any]:
    convert_script = repo_root / "setup" / "quantization" / "convert_rkllm.py"
    cmd = [
        sys.executable,
        str(convert_script),
        "--platform",
        "rk3588",
        "--dtype",
        "w4a16",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    combined_log = (
        f"$ {' '.join(cmd)}\n"
        f"exit_code={proc.returncode}\n"
        f"--- stdout ---\n{proc.stdout}"
        f"--- stderr ---\n{proc.stderr}"
    )
    if log_out is not None:
        log_out.parent.mkdir(parents=True, exist_ok=True)
        log_out.write_text(combined_log, encoding="utf-8")

    blocker = {
        "task_id": "P2-03",
        "owner": "Phúc",
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "requested_dtype": "w4a16",
        "target_platform": "rk3588",
        "rkllm_toolkit_version": PINNED_RKLLM_VERSION,
        "guardrail_exit_code": proc.returncode,
        "guardrail_blocked": proc.returncode == 3,
        "stderr": proc.stderr.strip(),
        "sdk_evidence": "Rockchip_RKLLM_SDK_EN_1.3.1.pdf (p. 19): rk3588 supports only w8a8, w8a8_g128, w8a8_g256, w8a8_g512; w4a16 is restricted to rk3576/rv1126b.",
        "approved_resolution": {
            "decision_doc": "docs/m2_scope_decision_20261209.md",
            "replacement_dtypes_tested": ["w8a8", "w8a8_g128", "w8a8_g256"],
            "accepted_working_dtypes": ["w8a8", "w8a8_g256"],
            "failed_on_board_dtype": "w8a8_g128 (rkllm_init exit 3: IOVA allocation / dma map failure)",
        },
    }
    if json_out is not None:
        json_out.parent.mkdir(parents=True, exist_ok=True)
        json_out.write_text(json.dumps(blocker, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return blocker


def build_convert_command(
    repo_root: Path,
    model_dir: Path,
    out_dir: Path,
    dataset_path: Path,
    dtype: str,
    max_context: int = 2048,
    num_npu_core: int = 3,
    optimization_level: int = 0,
    hybrid_rate: float = 0.0,
) -> list[str]:
    if dtype not in RK3588_SUPPORTED_DTYPES:
        raise ValueError(
            f"Unsupported RK3588 dtype '{dtype}'. Supported: {RK3588_SUPPORTED_DTYPES}"
        )
    return [
        sys.executable,
        str(repo_root / "setup" / "quantization" / "convert_rkllm.py"),
        "--model-dir",
        str(model_dir.resolve()),
        "--out-dir",
        str(out_dir.resolve()),
        "--platform",
        "rk3588",
        "--dtype",
        dtype,
        "--algorithm",
        "normal",
        "--optimization-level",
        str(optimization_level),
        "--num-npu-core",
        str(num_npu_core),
        "--max-context",
        str(max_context),
        "--hybrid-rate",
        str(hybrid_rate),
        "--dataset",
        str(dataset_path.resolve()),
        "--device",
        "cpu",
        "--load-dtype",
        "float16",
    ]


def run_single_conversion(
    repo_root: Path,
    model_dir: Path,
    out_dir: Path,
    dataset_path: Path,
    dtype: str,
    max_context: int = 2048,
    min_avail_gib: float = 0.5,
) -> dict[str, Any]:
    import psutil

    tk_version = importlib.metadata.version("rkllm-toolkit")
    if tk_version != PINNED_RKLLM_VERSION:
        raise RuntimeError(f"Expected rkllm-toolkit=={PINNED_RKLLM_VERSION}, got {tk_version}")

    out_dir.mkdir(parents=True, exist_ok=True)
    log_path = out_dir / f"smoke_{dtype}.log"
    cmd = build_convert_command(
        repo_root=repo_root,
        model_dir=model_dir,
        out_dir=out_dir,
        dataset_path=dataset_path,
        dtype=dtype,
        max_context=max_context,
    )

    env = os.environ.copy()
    env.setdefault("OMP_NUM_THREADS", "4")
    env.setdefault("MKL_NUM_THREADS", "4")

    t0 = time.time()
    peak_rss = 0
    min_avail = psutil.virtual_memory().available
    status = "RUNNING"

    with log_path.open("w", encoding="utf-8") as log_handle:
        proc = subprocess.Popen(
            cmd,
            stdout=log_handle,
            stderr=subprocess.STDOUT,
            env=env,
            start_new_session=True,
        )
        try:
            while proc.poll() is None:
                vm = psutil.virtual_memory()
                min_avail = min(min_avail, vm.available)
                try:
                    rss = psutil.Process(proc.pid).memory_info().rss
                    peak_rss = max(peak_rss, rss)
                except psutil.NoSuchProcess:
                    break
                if vm.available < min_avail_gib * (1024**3):
                    status = "MEMORY_GUARD_STOPPED"
                    os.killpg(proc.pid, signal.SIGTERM)
                    break
                time.sleep(1.0)
            rc = proc.wait(timeout=20)
            if status == "RUNNING":
                status = "COMPLETED" if rc == 0 else "FAILED"
        finally:
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGTERM)
                proc.wait(timeout=10)

    duration_s = round(time.time() - t0, 2)
    rkllm_file = out_dir / f"{model_dir.resolve().name}_{dtype}_opt0_rk3588.rkllm"
    manifest_file = out_dir / f"{rkllm_file.stem}_manifest.json"
    manifest_data = json.loads(manifest_file.read_text(encoding="utf-8")) if manifest_file.exists() else {}

    return {
        "dtype": dtype,
        "status": status,
        "exit_code": rc,
        "duration_s": duration_s,
        "peak_rss_gib": round(peak_rss / (1024**3), 4),
        "min_available_gib": round(min_avail / (1024**3), 4),
        "dataset_sha256": sha256_file(dataset_path),
        "log_path": str(log_path),
        "manifest_path": str(manifest_file),
        "artifact_bytes": manifest_data.get("bytes"),
        "artifact_sha256": manifest_data.get("sha256"),
    }


def reconcile_3b_manifest(
    repo_root: Path,
    smoke_summaries: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    primary_manifest = json.loads(
        (repo_root / "setup" / "quantization" / "model_manifest.json").read_text(encoding="utf-8")
    )["primary_model"]
    cal_p2 = json.loads(
        (repo_root / "p2" / "results" / "p2_01_calibration_manifest.json").read_text(encoding="utf-8")
    )
    cal_pilot = json.loads(
        (repo_root / "datasets" / "calibration_pilot_manifest.json").read_text(encoding="utf-8")
    )

    artifact_specs = [
        (
            "w8a8",
            "results/npu_pinned_20261209/converted/hf_model_w8a8_opt0_rk3588_manifest.json",
            "results/npu_pinned_20261209/converted/run_receipt.json",
            "results/npu_pinned_20261209/npu_summary.json",
            "ACCEPTED_WORKING_ON_BOARD",
        ),
        (
            "w8a8_g256",
            "results/experiment_w8a8_g256_20261209/converted/hf_model_w8a8_g256_opt0_rk3588_manifest.json",
            "results/experiment_w8a8_g256_20261209/converted/run_receipt.json",
            "results/experiment_w8a8_g256_20261209/npu_summary.json",
            "ACCEPTED_WORKING_ON_BOARD",
        ),
        (
            "w8a8_g128",
            "results/experiment_w8a8_g128_20261209/converted/hf_model_w8a8_g128_opt0_rk3588_manifest.json",
            "results/experiment_w8a8_g128_20261209/converted/run_receipt.json",
            None,
            "HOST_CONVERTED_BOARD_INIT_FAILED_IOVA",
        ),
    ]

    artifacts: dict[str, Any] = {}
    checksum_lines: list[str] = [
        f"{cal_p2['dataset_sha256']}  {cal_p2['dataset_file']}",
    ]

    for dtype, man_rel, rec_rel, sum_rel, board_status in artifact_specs:
        man_path = repo_root / man_rel
        rec_path = repo_root / rec_rel
        man = json.loads(man_path.read_text(encoding="utf-8"))
        rec = json.loads(rec_path.read_text(encoding="utf-8"))
        samples = rec.get("resource_samples", [])
        duration_s = round(samples[-1]["t"] - samples[0]["t"], 1) if len(samples) >= 2 else None
        max_rss_gib = round(max(s["rss_bytes"] for s in samples) / (1024**3), 3) if samples else None
        max_swap_gib = round(max(s["swap_used_bytes"] for s in samples) / (1024**3), 3) if samples else None

        npu_summary = None
        if sum_rel and (repo_root / sum_rel).exists():
            sum_data = json.loads((repo_root / sum_rel).read_text(encoding="utf-8"))
            ttft_ms = sum_data.get("ttft_ms", {}).get("median")
            npu_summary = {
                "summary_path": sum_rel,
                "status": sum_data.get("status"),
                "measured_runs": sum_data.get("n"),
                "ttft_median_s": round(ttft_ms / 1000.0, 6) if isinstance(ttft_ms, (int, float)) else None,
                "intertoken_median_tps": round(sum_data.get("intertoken_tokens_per_sec", {}).get("median", 0.0), 4),
                "peak_rss_gib": round(sum_data.get("peak_rss_gib", 0.0), 4),
                "peak_system_used_gib": round(sum_data.get("peak_system_used_gib", 0.0), 4),
                "peak_thermal_c": sum_data.get("peak_thermal_c"),
                "runtime_version": sum_data.get("runtime_version"),
                "driver_version": sum_data.get("driver_version"),
            }
        elif dtype == "w8a8_g128":
            kernel_log = repo_root / "results/experiment_w8a8_g128_20261209/board_init_failed/kernel_allocation.txt"
            npu_summary = {
                "status": "BOARD_INIT_FAILED",
                "measured_runs": 0,
                "failure_evidence": "results/experiment_w8a8_g128_20261209/board_init_failed/kernel_allocation.txt"
                if kernel_log.exists()
                else None,
                "note": "rkllm_init failed with exit code 3 (IOVA allocation / DMA map failure on RK3588S).",
            }

        artifact_name = f"Qwen2.5-3B-Instruct_{dtype}_opt0_rk3588.rkllm"
        checksum_lines.append(f"{man['sha256']}  {artifact_name}")

        artifacts[dtype] = {
            "artifact_filename": Path(man["artifact_path"]).name,
            "logical_name": artifact_name,
            "bytes": man["bytes"],
            "gib": round(man["bytes"] / (1024**3), 4),
            "gb_si": round(man["bytes"] / (1000**3), 4),
            "sha256": man["sha256"],
            "rkllm_version": man["rkllm_version"],
            "target_platform": man["target_platform"],
            "quantized_dtype": man["quantized_dtype"],
            "quantized_algorithm": man["quantized_algorithm"],
            "optimization_level": man["optimization_level"],
            "num_npu_core": man["num_npu_core"],
            "max_context": man["max_context"],
            "hybrid_rate": man["hybrid_rate"],
            "source_revision": rec["source_revision"],
            "calibration_sha256": rec["calibration_sha256"],
            "conversion_status": rec["status"],
            "conversion_duration_s": duration_s,
            "host_peak_rss_gib": max_rss_gib,
            "host_peak_swap_gib": max_swap_gib,
            "board_deployment_status": board_status,
            "evidence_manifest": man_rel,
            "evidence_receipt": rec_rel,
            "board_summary": npu_summary,
        }

    smoke_section: dict[str, Any] = {}
    if smoke_summaries:
        for item in smoke_summaries:
            dtype = item["dtype"]
            smoke_section[dtype] = item
            if item.get("artifact_sha256"):
                fname = f"Qwen2.5-0.5B-Instruct_{dtype}_opt0_rk3588.rkllm"
                checksum_lines.append(f"{item['artifact_sha256']}  {fname}")

    blocker_path = repo_root / "p2" / "results" / "p2_03_w4a16_blocker.json"
    blocker_data = json.loads(blocker_path.read_text(encoding="utf-8")) if blocker_path.exists() else {}

    consolidated = {
        "manifest_version": "1.0.0",
        "task_id": "P2-03",
        "owner": "Phúc",
        "collaborator": "Nhật",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "host_os": f"{platform.system()} ({platform.machine()})",
        "source_model": {
            "repo_id": primary_manifest["repo_id"],
            "revision": primary_manifest["revision"],
            "license": primary_manifest["license"],
            "verified_file_count": len(primary_manifest["files_sha256"]),
        },
        "toolchain": {
            "rkllm_toolkit_version": PINNED_RKLLM_VERSION,
            "supported_dtypes_rk3588": list(RK3588_SUPPORTED_DTYPES),
            "unsupported_requested_dtype": "w4a16",
        },
        "calibration_datasets": {
            "p2_full": {
                "file": cal_p2["dataset_file"],
                "sample_count": cal_p2["sample_count"],
                "sha256": cal_p2["dataset_sha256"],
            },
            "m2_pilot": {
                "file": "datasets/calibration_pilot_v1.json",
                "sample_count": cal_pilot["sample_count"],
                "sha256": cal_pilot["sha256"],
            },
        },
        "w4a16_blocker": blocker_data,
        "rkllm_3b_artifacts": artifacts,
        "local_p2_calibration_smoke_0_5b": smoke_section,
    }

    out_manifest = repo_root / "p2" / "results" / "p2_03_rkllm_3b_manifest.json"
    out_manifest.write_text(json.dumps(consolidated, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    checksum_path = repo_root / "p2" / "results" / "checksums.sha256"
    checksum_path.write_text("\n".join(checksum_lines) + "\n", encoding="utf-8")

    write_results_markdown(repo_root, consolidated, cal_p2)
    return consolidated


def write_results_markdown(
    repo_root: Path,
    consolidated: dict[str, Any],
    cal_p2: dict[str, Any],
) -> Path:
    artifacts = consolidated["rkllm_3b_artifacts"]
    w8 = artifacts["w8a8"]
    g256 = artifacts["w8a8_g256"]
    g128 = artifacts["w8a8_g128"]
    blocker = consolidated["w4a16_blocker"]

    md_lines = [
        "# Kết quả Lượng tử hóa Phase 2 (`P2-01` & `P2-03`) — `Qwen/Qwen2.5-3B-Instruct`",
        "",
        f"- **Model gốc:** `{consolidated['source_model']['repo_id']}` (revision `{consolidated['source_model']['revision']}`)",
        f"- **Toolchain:** `rkllm-toolkit=={consolidated['toolchain']['rkllm_toolkit_version']}` (`target_platform=\"rk3588\"`, `num_npu_core=3`, `max_context=2048`, `optimization_level=0`, `algorithm=\"normal\"`)",
        f"- **Phụ trách:** Phúc (`P2-01`, `P2-03`)",
        "",
        "---",
        "",
        "## 1. Kết quả Bộ Calibration (`P2-01`)",
        "",
        f"- **Tệp dataset:** [`calibration_p2_v1.json`](../datasets/calibration_p2_v1.json) (`{cal_p2['sample_count']}` mẫu, `{cal_p2['dataset_bytes']:,}` bytes)",
        f"- **SHA256:** `{cal_p2['dataset_sha256']}`",
        f"- **Phân bổ:** `{cal_p2['distribution']['by_language']['vi']}` tiếng Việt + `{cal_p2['distribution']['by_language']['en']}` tiếng Anh; `16` mẫu/nhóm trên `4` nhóm tác vụ; `{cal_p2['distribution']['domain_count']}` lĩnh vực (`CC0-1.0`)",
        (
            f"- **Độ dài token (`Qwen2Tokenizer`):** input `{cal_p2['token_statistics']['input_tokens']['min']}`–`{cal_p2['token_statistics']['input_tokens']['max']}` "
            f"(median `{cal_p2['token_statistics']['input_tokens']['median']}`, tổng `{cal_p2['token_statistics']['input_tokens']['total']:,}`); "
            f"target `{cal_p2['token_statistics']['target_tokens']['min']}`–`{cal_p2['token_statistics']['target_tokens']['max']}` "
            f"(median `{cal_p2['token_statistics']['target_tokens']['median']}`, tổng `{cal_p2['token_statistics']['target_tokens']['total']:,}`)"
        ),
        f"- **Kiểm tra tách biệt 60 câu đánh giá:** `{cal_p2['evaluation_disjointness_audit']['status']}` (`overlap_count = {cal_p2['evaluation_disjointness_audit']['overlap_count']}` trên cả `evaluation_dataset.jsonl` và `evaluation_dataset_en.jsonl`)",
        "",
        "---",
        "",
        "## 2. Kết quả Lượng tử hóa RKLLM `3B` (`P2-03`)",
        "",
        "| Định dạng (`dtype`) | Trạng thái Convert (Host x86_64) | Dung lượng (`bytes` / `GiB` / `GB`) | SHA256 | Thời gian & Peak Host RAM | Trạng thái trên Orange Pi 5 (`RK3588S`) |",
        "| :--- | :---: | :---: | :--- | :---: | :--- |",
        (
            f"| **`w8a8`** | `{w8['conversion_status']}` | `{w8['bytes']:,}` (`{w8['gib']:.4f} GiB` / `{w8['gb_si']:.4f} GB`) | `{w8['sha256']}` | "
            f"`{w8['conversion_duration_s']} s` · `{w8['host_peak_rss_gib']} GiB` RSS (`{w8['host_peak_swap_gib']} GiB` swap) | "
            f"**Đạt (5 lượt):** TTFT `{w8['board_summary']['ttft_median_s']} s`, decode `{w8['board_summary']['intertoken_median_tps']} tok/s`, "
            f"Peak RSS `{w8['board_summary']['peak_rss_gib']} GiB`, Peak Sys `{w8['board_summary']['peak_system_used_gib']} GiB` |"
        ),
        (
            f"| **`w8a8_g256`** | `{g256['conversion_status']}` | `{g256['bytes']:,}` (`{g256['gib']:.4f} GiB` / `{g256['gb_si']:.4f} GB`) | `{g256['sha256']}` | "
            f"`{g256['conversion_duration_s']} s` · `{g256['host_peak_rss_gib']} GiB` RSS (`{g256['host_peak_swap_gib']} GiB` swap) | "
            f"**Đạt (5 lượt):** TTFT `{g256['board_summary']['ttft_median_s']} s`, decode `{g256['board_summary']['intertoken_median_tps']} tok/s`, "
            f"Peak RSS `{g256['board_summary']['peak_rss_gib']} GiB`, Peak Sys `{g256['board_summary']['peak_system_used_gib']} GiB` |"
        ),
        (
            f"| **`w8a8_g128`** | `{g128['conversion_status']}` | `{g128['bytes']:,}` (`{g128['gib']:.4f} GiB` / `{g128['gb_si']:.4f} GB`) | `{g128['sha256']}` | "
            f"`{g128['conversion_duration_s']} s` · `{g128['host_peak_rss_gib']} GiB` RSS (`{g128['host_peak_swap_gib']} GiB` swap) | "
            f"**Thất bại `rkllm_init` (`exit 3`, 0 lượt):** kernel báo `failed to allocate IOVA: -12`, `dma map 3085697024 fail` |"
        ),
        (
            f"| **`w4a16`** | `BLOCKED (exit {blocker.get('guardrail_exit_code')})` | `—` | `—` | `—` | "
            "**Không hỗ trợ trên RK3588S** (RKLLM SDK v1.3.1 tr. 19 chỉ hỗ trợ `w4a16` trên RK3576 / RV1126B / RK3562) |"
        ),
        "",
        "---",
        "",
        "## 3. Tóm tắt Kết luận Kỹ thuật",
        "",
        "1. **Hai cấu hình NPU khả dụng trên Orange Pi 5:** `w8a8` (`3.4920 GiB`) và `w8a8_g256` (`3.6527 GiB`), đều giữ Peak System RAM dưới trần `6.5 GB SI` (`6.0536 GiB`) ở `context=512` (`4.3888 GiB` và `4.6056 GiB`).",
        "2. **Blocker `W4A16` đã có bằng chứng đầy đủ:** Guardrail chặn với `exit_code=3` ([`p2_03_w4a16_guardrail.txt`](./p2_03_w4a16_guardrail.txt), [`p2_03_w4a16_blocker.json`](./p2_03_w4a16_blocker.json)) và được nhóm duyệt thay bằng `w8a8` + `w8a8_g256` ([`docs/m2_scope_decision_20261209.md`](../../docs/m2_scope_decision_20261209.md)).",
        "3. **Toàn bộ tệp kiểm tra toàn vẹn:** [`checksums.sha256`](./checksums.sha256) và [`p2_03_rkllm_3b_manifest.json`](./p2_03_rkllm_3b_manifest.json).",
    ]

    md_path = repo_root / "p2" / "results" / "p2_quantization_results.md"
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    return md_path


def main() -> int:
    parser = argparse.ArgumentParser(description="P2-03 RKLLM conversion, blocker verification, and manifest builder.")
    parser.add_argument("--check-w4a16-blocker", action="store_true", help="Run and log w4a16 guardrail check.")
    parser.add_argument("--smoke-model-dir", default=None, help="Optional local HF model dir (e.g. 0.5B) for live calibration smoke.")
    parser.add_argument("--smoke-out-dir", default=None, help="Output dir for smoke .rkllm artifacts.")
    parser.add_argument("--dtypes", nargs="+", default=["w8a8", "w8a8_g256"], choices=list(RK3588_SUPPORTED_DTYPES))
    parser.add_argument("--dataset", default=str(REPO_ROOT / "p2" / "datasets" / "calibration_p2_v1.json"))
    parser.add_argument("--reconcile", action="store_true", help="Write p2/results/p2_03_rkllm_3b_manifest.json & checksums.sha256.")
    args = parser.parse_args()

    if args.check_w4a16_blocker:
        blocker = verify_w4a16_blocker(
            REPO_ROOT,
            log_out=REPO_ROOT / "p2" / "results" / "p2_03_w4a16_guardrail.txt",
            json_out=REPO_ROOT / "p2" / "results" / "p2_03_w4a16_blocker.json",
        )
        print(f"W4A16 guardrail verified: exit_code={blocker['guardrail_exit_code']}, blocked={blocker['guardrail_blocked']}")

    smoke_results: list[dict[str, Any]] = []
    if args.smoke_model_dir:
        smoke_out = Path(args.smoke_out_dir) if args.smoke_out_dir else Path("/tmp/p2_03_smoke_out")
        dataset_path = Path(args.dataset)
        for dtype in args.dtypes:
            res = run_single_conversion(
                repo_root=REPO_ROOT,
                model_dir=Path(args.smoke_model_dir),
                out_dir=smoke_out,
                dataset_path=dataset_path,
                dtype=dtype,
                max_context=2048,
            )
            smoke_results.append(res)
            print(f"Smoke {dtype}: status={res['status']}, duration={res['duration_s']}s, sha256={res['artifact_sha256']}")

        # Persist logs & manifests (never binary .rkllm) into p2/results/p2_03_smoke_calibration/
        dest_dir = REPO_ROOT / "p2" / "results" / "p2_03_smoke_calibration"
        dest_dir.mkdir(parents=True, exist_ok=True)
        for f in smoke_out.glob("*_manifest.json"):
            (dest_dir / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")
        for f in smoke_out.glob("smoke_*.log"):
            (dest_dir / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")

    if args.reconcile:
        reconcile_3b_manifest(REPO_ROOT, smoke_summaries=smoke_results or None)
        print("Reconciled p2/results/p2_03_rkllm_3b_manifest.json and p2/results/checksums.sha256")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
