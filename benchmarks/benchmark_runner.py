#!/usr/bin/env python3
"""
benchmark_runner.py
Unified CPU (llama.cpp) and NPU (RKLLM) benchmark runner & schema logger for Edge SLM Research.
Deliverable for Task P0-12 (Hưng — Benchmark & Evaluation Lead).
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
import tempfile
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import psutil

SAFE_BUDGET_GIB = 6.5
SCHEMA_VERSION = "1.0.0"

LLAMACPP_SHORT_PERF_RE = re.compile(
    r"\[\s*Prompt:\s*([0-9]+(?:\.[0-9]+)?)\s*t/s\s*\|\s*Generation:\s*([0-9]+(?:\.[0-9]+)?)\s*t/s\s*\]"
)
LLAMACPP_PROMPT_EVAL_RE = re.compile(
    r"prompt eval time\s*=\s*([0-9]+(?:\.[0-9]+)?)\s*ms\s*/\s*([0-9]+)\s*tokens.*?([0-9]+(?:\.[0-9]+)?)\s*tokens per second"
)
LLAMACPP_EVAL_RE = re.compile(
    r"(?<!prompt )eval time\s*=\s*([0-9]+(?:\.[0-9]+)?)\s*ms\s*/\s*([0-9]+)\s*runs.*?([0-9]+(?:\.[0-9]+)?)\s*tokens per second"
)

RKLLM_INIT_RE = re.compile(r"Model init time \(ms\)\s+([0-9]+(?:\.[0-9]+)?)")
RKLLM_PREFILL_RE = re.compile(
    r"Prefill\s+([0-9]+(?:\.[0-9]+)?)\s+([0-9]+)\s+[0-9]+(?:\.[0-9]+)?\s+([0-9]+(?:\.[0-9]+)?)"
)
RKLLM_GENERATE_RE = re.compile(
    r"Generate\s+([0-9]+(?:\.[0-9]+)?)\s+([0-9]+)\s+[0-9]+(?:\.[0-9]+)?\s+([0-9]+(?:\.[0-9]+)?)"
)
RKLLM_PEAK_MEM_RE = re.compile(
    r"Peak Memory Usage \(MB\)\s*(?:\r?\n)+\s*(?:I\s+rkllm:\s*)?([0-9]+(?:\.[0-9]+)?)"
)


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read_soc_thermal_c() -> float | None:
    """Read Linux thermal_zone0 temperature in Celsius; return None if unavailable."""
    thermal_path = Path("/sys/class/thermal/thermal_zone0/temp")
    if not thermal_path.exists():
        return None
    try:
        raw = thermal_path.read_text(encoding="utf-8").strip()
        return round(float(raw) / 1000.0, 1)
    except (OSError, ValueError):
        return None


def load_jsonl_dataset(path: Path, max_prompts: int | None = None, prompt_id: str | None = None) -> list[dict[str, Any]]:
    """Load stratified evaluation dataset from JSONL with optional filtering."""
    records: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_no, raw_line in enumerate(handle, start=1):
            stripped = raw_line.strip()
            if not stripped:
                continue
            try:
                item = json.loads(stripped)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON at {path}:{line_no}: {exc}") from exc
            if prompt_id and item.get("id") != prompt_id:
                continue
            records.append(item)
            if max_prompts is not None and len(records) >= max_prompts:
                break
    return records


def parse_llamacpp_metrics(stdout: str, stderr: str) -> dict[str, float | int | None]:
    """Extract prompt/decode throughput and token counts from llama.cpp output."""
    combined = f"{stdout}\n{stderr}"
    prompt_tokens: int | None = None
    generated_tokens: int | None = None
    ttft_ms: float | None = None
    prefill_ms: float | None = None
    prefill_tps: float | None = None
    decode_tps: float | None = None

    short_match = LLAMACPP_SHORT_PERF_RE.search(combined)
    if short_match:
        prefill_tps = float(short_match.group(1))
        decode_tps = float(short_match.group(2))

    prompt_match = LLAMACPP_PROMPT_EVAL_RE.search(combined)
    if prompt_match:
        prefill_ms = round(float(prompt_match.group(1)), 2)
        prompt_tokens = int(prompt_match.group(2))
        prefill_tps = float(prompt_match.group(3))

    eval_match = LLAMACPP_EVAL_RE.search(combined)
    if eval_match:
        generated_tokens = int(eval_match.group(2))
        decode_tps = float(eval_match.group(3))

    return {
        "model_init_ms": None,
        "prompt_tokens": prompt_tokens,
        "generated_tokens": generated_tokens,
        "ttft_ms": ttft_ms,
        "prefill_ms": prefill_ms,
        "prefill_tokens_per_sec": prefill_tps,
        "decode_tokens_per_sec": decode_tps,
    }


def parse_rkllm_metrics(stdout: str, stderr: str) -> tuple[dict[str, float | int | None], float | None]:
    """Extract RKLLM init time, prefill/generate throughput, and peak memory (MB)."""
    combined = f"{stdout}\n{stderr}"
    init_ms: float | None = None
    prompt_tokens: int | None = None
    generated_tokens: int | None = None
    ttft_ms: float | None = None
    prefill_ms: float | None = None
    prefill_tps: float | None = None
    decode_tps: float | None = None
    peak_mem_mib: float | None = None

    init_match = RKLLM_INIT_RE.search(combined)
    if init_match:
        init_ms = float(init_match.group(1))

    prefill_match = RKLLM_PREFILL_RE.search(combined)
    if prefill_match:
        prefill_ms = float(prefill_match.group(1))
        prompt_tokens = int(prefill_match.group(2))
        prefill_tps = float(prefill_match.group(3))

    gen_match = RKLLM_GENERATE_RE.search(combined)
    if gen_match:
        generated_tokens = int(gen_match.group(2))
        decode_tps = float(gen_match.group(3))

    mem_match = RKLLM_PEAK_MEM_RE.search(combined)
    if mem_match:
        # RKLLM prints MB (decimal/MiB label in runtime log); record directly for telemetry consistency
        peak_mem_mib = float(mem_match.group(1))

    return (
        {
            "model_init_ms": init_ms,
            "prompt_tokens": prompt_tokens,
            "generated_tokens": generated_tokens,
            "ttft_ms": ttft_ms,
            "prefill_ms": prefill_ms,
            "prefill_tokens_per_sec": prefill_tps,
            "decode_tokens_per_sec": decode_tps,
        },
        peak_mem_mib,
    )


def validate_record_against_schema(record: dict[str, Any], schema: dict[str, Any]) -> list[str]:
    """Validate a benchmark record against configs/result_schema.json required structure."""
    errors: list[str] = []

    for req_key in schema.get("required", []):
        if req_key not in record:
            errors.append(f"Missing top-level field: {req_key}")

    props = schema.get("properties", {})
    for key, spec in props.items():
        if key not in record:
            continue
        val = record[key]
        if "const" in spec and val != spec["const"]:
            errors.append(f"Field '{key}' must equal '{spec['const']}', got '{val}'")
        if "enum" in spec and val not in spec["enum"]:
            errors.append(f"Field '{key}' value '{val}' not in {spec['enum']}")
        if spec.get("type") == "object" and isinstance(val, dict):
            for sub_req in spec.get("required", []):
                if sub_req not in val:
                    errors.append(f"Missing '{key}.{sub_req}'")
            for sub_key, sub_spec in spec.get("properties", {}).items():
                if sub_key not in val:
                    continue
                sub_val = val[sub_key]
                if "enum" in sub_spec and sub_val not in sub_spec["enum"]:
                    errors.append(f"Field '{key}.{sub_key}' value '{sub_val}' not in {sub_spec['enum']}")
                expected_type = sub_spec.get("type")
                if sub_val is None:
                    if not (isinstance(expected_type, list) and "null" in expected_type):
                        errors.append(f"Field '{key}.{sub_key}' cannot be null")
                elif expected_type == "boolean" and not isinstance(sub_val, bool):
                    errors.append(f"Field '{key}.{sub_key}' must be boolean")
    return errors


def _format_chatml_prompt(user_prompt: str) -> str:
    return (
        "<|im_start|>system\n"
        "You are a concise, accurate AI assistant.<|im_end|>\n"
        f"<|im_start|>user\n{user_prompt}<|im_end|>\n"
        "<|im_start|>assistant\n"
    )


def run_single_prompt(
    backend: str,
    model_path: str,
    model_name: str,
    quantization: str,
    milestone: str,
    context_length: int,
    prompt_item: dict[str, Any],
    max_new_tokens: int,
    threads: int,
    npu_cores: int,
    binary_path: str | None,
    rkllm_lib_dir: str | None,
    temperature: float,
    is_warmup: bool,
    timeout_sec: int,
) -> dict[str, Any]:
    """Execute one inference prompt (or dry-run simulation) and collect full telemetry."""
    prompt_id = str(prompt_item["id"])
    category = prompt_item.get("category")
    user_prompt = str(prompt_item["prompt"])
    run_id = f"{milestone.lower()}-{backend}-{prompt_id}-{uuid.uuid4().hex[:8]}"

    model_format = "rkllm" if backend == "rkllm" else "gguf"
    file_size_mib = None
    if model_path and os.path.exists(model_path):
        file_size_mib = round(os.path.getsize(model_path) / (1024**2), 2)

    vm_before = psutil.virtual_memory()
    swap_before = psutil.swap_memory()
    temp_start = read_soc_thermal_c()

    if backend == "dry-run":
        t0 = time.monotonic()
        approx_prompt_tokens = max(12, len(user_prompt.split()) * 2)
        approx_gen_tokens = min(max_new_tokens, 64)
        elapsed = round(time.monotonic() - t0 + 0.002, 4)
        vm_after = psutil.virtual_memory()
        used_gib = round((vm_after.total - vm_after.available) / (1024**3), 3)
        avail_gib = round(vm_after.available / (1024**3), 3)

        return {
            "schema_version": SCHEMA_VERSION,
            "run_id": run_id,
            "timestamp_utc": utc_now_iso(),
            "milestone": milestone,
            "is_dry_run": True,
            "is_warmup": is_warmup,
            "hardware": {
                "board": "Orange Pi 5",
                "soc": "Rockchip RK3588S",
                "architecture": "aarch64",
                "safe_budget_gib": SAFE_BUDGET_GIB,
            },
            "model": {
                "name": model_name,
                "hf_repo": "Qwen/Qwen2.5-3B-Instruct",
                "format": model_format,
                "quantization": quantization,
                "file_size_mib": file_size_mib,
            },
            "runtime": {
                "backend": "dry-run",
                "version": "schema-dry-run-1.0",
                "threads": threads,
                "npu_cores": None,
            },
            "experiment": {
                "prompt_id": prompt_id,
                "category": category,
                "turn_index": None,
                "context_length": context_length,
                "max_new_tokens": max_new_tokens,
                "temperature": temperature,
            },
            "metrics": {
                "model_init_ms": None,
                "prompt_tokens": approx_prompt_tokens,
                "generated_tokens": approx_gen_tokens,
                "ttft_ms": 120.0,
                "prefill_tokens_per_sec": round(approx_prompt_tokens / 0.12, 2),
                "decode_tokens_per_sec": 15.0,
                "total_elapsed_sec": elapsed,
            },
            "system_telemetry": {
                "peak_rss_mib": round(psutil.Process().memory_info().rss / (1024**2), 2),
                "sys_ram_used_peak_gib": used_gib,
                "sys_ram_available_min_gib": avail_gib,
                "zram_used_delta_mib": 0.0,
                "temp_start_c": temp_start,
                "temp_peak_c": temp_start,
                "temp_end_c": read_soc_thermal_c(),
                "within_budget_6_5_gib": used_gib <= SAFE_BUDGET_GIB,
                "oom_flag": False,
            },
            "status": {
                "exit_code": 0,
                "ok": True,
                "error_message": None,
                "output_preview": f"[DRY-RUN] Validated prompt {prompt_id} ({category})",
            },
        }

    if not binary_path or not os.path.exists(binary_path):
        raise FileNotFoundError(f"Runtime binary not found: {binary_path}")
    if not model_path or not os.path.exists(model_path):
        raise FileNotFoundError(f"Model artifact not found: {model_path}")

    env = os.environ.copy()
    stdin_payload: str | None = None
    if backend == "llamacpp":
        cmd = [
            binary_path,
            "-m",
            model_path,
            "-p",
            _format_chatml_prompt(user_prompt),
            "-n",
            str(max_new_tokens),
            "-t",
            str(threads),
            "-c",
            str(context_length),
            "--temp",
            str(temperature),
            "--repeat-penalty",
            "1.1",
            "--single-turn",
            "--simple-io",
        ]
    elif backend == "rkllm":
        if rkllm_lib_dir:
            current_ld = env.get("LD_LIBRARY_PATH", "")
            env["LD_LIBRARY_PATH"] = f"{rkllm_lib_dir}:{current_ld}" if current_ld else rkllm_lib_dir
        env.setdefault("RKLLM_LOG_LEVEL", "1")
        cmd = [binary_path, model_path, str(max_new_tokens), str(context_length)]
        stdin_payload = f"{user_prompt}\nexit\n"
    else:
        raise ValueError(f"Unsupported backend: {backend}")

    t_start = time.monotonic()
    proc = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE if stdin_payload is not None else None,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env,
    )

    # Drain both pipes while sampling; waiting to communicate until exit can
    # deadlock on verbose runtimes. communicate also owns stdin's lifecycle.
    collector = ThreadPoolExecutor(max_workers=1)
    output_future = collector.submit(proc.communicate, input=stdin_payload)

    peak_rss_bytes = 0
    min_avail_bytes = vm_before.available
    max_used_bytes = vm_before.total - vm_before.available
    temp_peak = temp_start
    timed_out = False

    while proc.poll() is None:
        if time.monotonic() - t_start > timeout_sec:
            proc.kill()
            timed_out = True
            break
        try:
            rss = psutil.Process(proc.pid).memory_info().rss
            if rss > peak_rss_bytes:
                peak_rss_bytes = rss
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

        vm_now = psutil.virtual_memory()
        min_avail_bytes = min(min_avail_bytes, vm_now.available)
        max_used_bytes = max(max_used_bytes, vm_now.total - vm_now.available)
        temp_now = read_soc_thermal_c()
        if temp_now is not None:
            temp_peak = temp_now if temp_peak is None else max(temp_peak, temp_now)
        time.sleep(0.05)

    stdout, stderr = output_future.result()
    collector.shutdown()
    elapsed = round(time.monotonic() - t_start, 3)
    temp_end = read_soc_thermal_c()
    swap_after = psutil.swap_memory()
    zram_delta_mib = round((swap_after.used - swap_before.used) / (1024**2), 2)

    if backend == "llamacpp":
        parsed_metrics = parse_llamacpp_metrics(stdout, stderr)
        rkllm_peak_mib = None
    else:
        parsed_metrics, rkllm_peak_mib = parse_rkllm_metrics(stdout, stderr)

    # Vendor "MB" has no verified conversion to MiB and is not process RSS.
    peak_rss_mib = round(peak_rss_bytes / (1024**2), 2) if peak_rss_bytes > 0 else None
    sys_used_peak_gib = round(max_used_bytes / (1024**3), 3)
    sys_avail_min_gib = round(min_avail_bytes / (1024**3), 3)
    oom_flag = (proc.returncode in (-9, 137)) or (sys_used_peak_gib > SAFE_BUDGET_GIB)
    within_budget = (sys_used_peak_gib <= SAFE_BUDGET_GIB) and not oom_flag
    ok = (proc.returncode == 0) and not timed_out and within_budget

    error_msg = None
    if timed_out:
        error_msg = f"Timed out after {timeout_sec}s"
    elif proc.returncode != 0:
        error_msg = f"Process exited with code {proc.returncode}"
    elif not within_budget:
        error_msg = f"Exceeded {SAFE_BUDGET_GIB} GiB safe memory budget ({sys_used_peak_gib} GiB)"

    preview = " ".join(stdout.strip().splitlines()[:4])[:240] if stdout else None

    return {
        "schema_version": SCHEMA_VERSION,
        "run_id": run_id,
        "timestamp_utc": utc_now_iso(),
        "milestone": milestone,
        "is_dry_run": False,
        "is_warmup": is_warmup,
        "hardware": {
            "board": "Orange Pi 5",
            "soc": "Rockchip RK3588S",
            "architecture": "aarch64",
            "safe_budget_gib": SAFE_BUDGET_GIB,
        },
        "model": {
            "name": model_name,
            "hf_repo": "Qwen/Qwen2.5-3B-Instruct",
            "format": model_format,
            "quantization": quantization,
            "file_size_mib": file_size_mib,
        },
        "runtime": {
            "backend": backend,
            "version": "1.3.1" if backend == "rkllm" else "llama.cpp",
            "threads": threads if backend == "llamacpp" else None,
            "npu_cores": npu_cores if backend == "rkllm" else None,
        },
        "experiment": {
            "prompt_id": prompt_id,
            "category": category,
            "turn_index": None,
            "context_length": context_length,
            "max_new_tokens": max_new_tokens,
            "temperature": temperature,
        },
        "metrics": {
            **parsed_metrics,
            "total_elapsed_sec": elapsed,
        },
        "system_telemetry": {
            "peak_rss_mib": peak_rss_mib,
            "sys_ram_used_peak_gib": sys_used_peak_gib,
            "sys_ram_available_min_gib": sys_avail_min_gib,
            "zram_used_delta_mib": zram_delta_mib,
            "temp_start_c": temp_start,
            "temp_peak_c": temp_peak,
            "temp_end_c": temp_end,
            "within_budget_6_5_gib": within_budget,
            "oom_flag": oom_flag,
        },
        "status": {
            "exit_code": proc.returncode if not timed_out else -1,
            "ok": ok,
            "error_message": error_msg,
            "output_preview": preview,
        },
    }


def write_csv_summary(records: list[dict[str, Any]], csv_path: Path) -> None:
    """Flatten schema records to a clean CSV table for Milestone reports."""
    fieldnames = [
        "run_id",
        "timestamp_utc",
        "milestone",
        "is_dry_run",
        "is_warmup",
        "model_name",
        "format",
        "quantization",
        "backend",
        "prompt_id",
        "category",
        "context_length",
        "max_new_tokens",
        "model_init_ms",
        "prompt_tokens",
        "generated_tokens",
        "ttft_ms",
        "prefill_tokens_per_sec",
        "decode_tokens_per_sec",
        "total_elapsed_sec",
        "peak_rss_mib",
        "sys_ram_used_peak_gib",
        "sys_ram_available_min_gib",
        "within_budget_6_5_gib",
        "oom_flag",
        "exit_code",
        "ok",
    ]
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for rec in records:
            writer.writerow(
                {
                    "run_id": rec["run_id"],
                    "timestamp_utc": rec["timestamp_utc"],
                    "milestone": rec["milestone"],
                    "is_dry_run": rec["is_dry_run"],
                    "is_warmup": rec["is_warmup"],
                    "model_name": rec["model"]["name"],
                    "format": rec["model"]["format"],
                    "quantization": rec["model"]["quantization"],
                    "backend": rec["runtime"]["backend"],
                    "prompt_id": rec["experiment"]["prompt_id"],
                    "category": rec["experiment"]["category"],
                    "context_length": rec["experiment"]["context_length"],
                    "max_new_tokens": rec["experiment"]["max_new_tokens"],
                    "model_init_ms": rec["metrics"]["model_init_ms"],
                    "prompt_tokens": rec["metrics"]["prompt_tokens"],
                    "generated_tokens": rec["metrics"]["generated_tokens"],
                    "ttft_ms": rec["metrics"]["ttft_ms"],
                    "prefill_tokens_per_sec": rec["metrics"]["prefill_tokens_per_sec"],
                    "decode_tokens_per_sec": rec["metrics"]["decode_tokens_per_sec"],
                    "total_elapsed_sec": rec["metrics"]["total_elapsed_sec"],
                    "peak_rss_mib": rec["system_telemetry"]["peak_rss_mib"],
                    "sys_ram_used_peak_gib": rec["system_telemetry"]["sys_ram_used_peak_gib"],
                    "sys_ram_available_min_gib": rec["system_telemetry"]["sys_ram_available_min_gib"],
                    "within_budget_6_5_gib": rec["system_telemetry"]["within_budget_6_5_gib"],
                    "oom_flag": rec["system_telemetry"]["oom_flag"],
                    "exit_code": rec["status"]["exit_code"],
                    "ok": rec["status"]["ok"],
                }
            )


def write_results_checkpoint(records: list[dict[str, Any]], output_json: Path, output_csv: Path) -> None:
    """Persist each validated prefix; JSON is authoritative if CSV lags.

    Replacements are atomic per file, not a two-file transaction. Use distinct
    output paths per invocation; this is not an automatic resume mechanism.
    """
    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    pending_json = pending_csv = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8',
                                         dir=output_json.parent, suffix='.tmp', delete=False) as handle:
            pending_json = Path(handle.name)
            json.dump(records, handle, indent=2, ensure_ascii=False)
            handle.write('\n')
            handle.flush()
            os.fsync(handle.fileno())
        pending_json.replace(output_json)
        with tempfile.NamedTemporaryFile(dir=output_csv.parent, suffix='.tmp', delete=False) as handle:
            pending_csv = Path(handle.name)
        write_csv_summary(records, pending_csv)
        pending_csv.replace(output_csv)
    finally:
        for path in (pending_json, pending_csv):
            if path is not None:
                path.unlink(missing_ok=True)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Edge SLM Research Benchmark Runner (P0-12)")
    parser.add_argument("--backend", choices=["llamacpp", "rkllm", "dry-run"], default="dry-run")
    parser.add_argument("--model-path", default="", help="Path to .gguf or .rkllm artifact")
    parser.add_argument("--model-name", default="Qwen2.5-3B-Instruct")
    parser.add_argument("--quantization", default="Q4_K_M")
    parser.add_argument("--milestone", choices=["P0", "M1", "M2", "M3", "M4"], default="P0")
    parser.add_argument("--context-length", type=int, default=2048)
    parser.add_argument("--max-new-tokens", type=int, default=128)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--npu-cores", type=int, default=3)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--binary-path", default=None, help="Override llama-cli or llm_demo path")
    parser.add_argument("--rkllm-lib-dir", default=None, help="Directory containing librkllmrt.so")
    parser.add_argument("--dataset", default="datasets/evaluation_dataset.jsonl")
    parser.add_argument("--prompt-id", default=None)
    parser.add_argument("--max-prompts", type=int, default=None)
    parser.add_argument("--warmup", action="store_true", help="Mark first prompt run as is_warmup=true")
    parser.add_argument("--timeout-sec", type=int, default=120)
    parser.add_argument("--schema", default="configs/result_schema.json")
    parser.add_argument("--output-json", default="results/p0_setup/sample_benchmark_results.json")
    parser.add_argument("--output-csv", default="results/p0_setup/sample_benchmark_results.csv")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    repo_root = Path(__file__).resolve().parent.parent

    dataset_path = Path(args.dataset)
    if not dataset_path.is_absolute():
        dataset_path = repo_root / dataset_path
    schema_path = Path(args.schema)
    if not schema_path.is_absolute():
        schema_path = repo_root / schema_path
    output_json = Path(args.output_json)
    if not output_json.is_absolute():
        output_json = repo_root / output_json
    output_csv = Path(args.output_csv)
    if not output_csv.is_absolute():
        output_csv = repo_root / output_csv

    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    prompts = load_jsonl_dataset(dataset_path, max_prompts=args.max_prompts, prompt_id=args.prompt_id)
    if not prompts:
        print("[ERROR] No matching prompts loaded from dataset.", file=sys.stderr)
        return 1

    binary_path = args.binary_path
    rkllm_lib_dir = args.rkllm_lib_dir
    if args.backend == "llamacpp" and not binary_path:
        binary_path = str(repo_root / "runtime" / "llama.cpp" / "build" / "bin" / "llama-cli")
    elif args.backend == "rkllm":
        if not binary_path:
            binary_path = str(repo_root / "runtime" / "rkllm" / "llm_demo")
        if not rkllm_lib_dir:
            rkllm_lib_dir = str(repo_root / "runtime" / "rkllm" / "lib")

    results: list[dict[str, Any]] = []
    for idx, prompt_item in enumerate(prompts):
        record = run_single_prompt(
            backend=args.backend,
            model_path=args.model_path,
            model_name=args.model_name,
            quantization=args.quantization,
            milestone=args.milestone,
            context_length=args.context_length,
            prompt_item=prompt_item,
            max_new_tokens=args.max_new_tokens,
            threads=args.threads,
            npu_cores=args.npu_cores,
            binary_path=binary_path,
            rkllm_lib_dir=rkllm_lib_dir,
            temperature=args.temperature,
            is_warmup=(args.warmup and idx == 0),
            timeout_sec=args.timeout_sec,
        )
        validation_errors = validate_record_against_schema(record, schema)
        if validation_errors:
            print(f"[ERROR] Schema validation failed for {record['run_id']}: {validation_errors}", file=sys.stderr)
            return 2
        results.append(record)
        write_results_checkpoint(results, output_json, output_csv)

    print(f"[OK] Wrote {len(results)} schema-validated records to {output_json} and {output_csv}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
