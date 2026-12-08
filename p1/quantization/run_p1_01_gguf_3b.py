#!/usr/bin/env python3
"""
P1-01: Download pinned Qwen/Qwen2.5-3B-Instruct (revision aa8e725),
verify SHA256 against quantization/model_manifest.json, convert to GGUF F16,
quantize to Q8_0 and Q4_K_M using pinned llama.cpp b12776, verify inference
load with llama-cli, and emit manifest + checksums.sha256.
"""

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
from pathlib import Path

from huggingface_hub import snapshot_download


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_hf_files(hf_dir: Path, expected_files: dict) -> dict:
    verified = {}
    for fname, spec in expected_files.items():
        fpath = hf_dir / fname
        if not fpath.exists():
            raise FileNotFoundError(f"Missing expected HF file: {fpath}")
        actual_bytes = fpath.stat().st_size
        if actual_bytes != spec["bytes"]:
            raise ValueError(f"Byte mismatch for {fname}: expected {spec['bytes']}, got {actual_bytes}")
        actual_sha = sha256_file(fpath)
        if actual_sha != spec["sha256"]:
            raise ValueError(f"SHA256 mismatch for {fname}: expected {spec['sha256']}, got {actual_sha}")
        verified[fname] = {"bytes": actual_bytes, "sha256": actual_sha, "verified": True}
    return verified


def run_smoke_inference(cli_exe: Path, gguf_path: Path, prompt: str = "Explain KV cache in one sentence.") -> dict:
    cmd = [
        str(cli_exe),
        "-m", str(gguf_path),
        "-p", prompt,
        "-n", "16",
        "-c", "512",
        "--temp", "0",
        "--no-display-prompt",
        "-st",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        raise RuntimeError(f"llama-cli smoke check failed for {gguf_path.name}:\n{proc.stderr}")
    return {
        "returncode": proc.returncode,
        "command": " ".join(cmd),
        "stdout_preview": proc.stdout.strip()[:300],
        "stderr_tail": proc.stderr.strip().splitlines()[-8:],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="P1-01: Convert Qwen2.5-3B-Instruct to GGUF Q8_0 and Q4_K_M.")
    parser.add_argument("--skip-smoke", action="store_true", help="Skip llama-cli load/inference smoke check.")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    manifest_in = json.loads((root / "quantization" / "model_manifest.json").read_text(encoding="utf-8"))
    primary = manifest_in["primary_model"]
    repo_id = primary["repo_id"]
    revision = primary["revision"]

    hf_dir = root / "models" / "Qwen2.5-3B-Instruct"
    out_dir = root / "models" / "gguf"
    cache_dir = root / ".hf_cache"
    manifest_out = root / "results" / "p1_01_gguf_3b_manifest.json"

    # Keep Hugging Face cache on the project drive (F:) rather than C:.
    os.environ["HF_HOME"] = str(cache_dir)
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"

    print(f"[1/4] Downloading {repo_id}@{revision} -> {hf_dir}")
    snapshot_download(
        repo_id=repo_id,
        revision=revision,
        local_dir=str(hf_dir),
        cache_dir=str(cache_dir),
    )

    print("[2/4] Verifying downloaded HF files against P0-13 locked SHA256 hashes...")
    verified_hf = verify_hf_files(hf_dir, primary["files_sha256"])
    print(f"Verified {len(verified_hf)} files successfully.")

    tools_dir = root / "tools" / "llama_cpp_b12776"
    convert_script = tools_dir / "repo" / "convert_hf_to_gguf.py"
    quantize_bin = tools_dir / "bin" / "llama-quantize.exe"
    cli_bin = tools_dir / "bin" / "llama-cli.exe"

    print("[3/4] Converting HF -> GGUF F16 and quantizing to Q8_0, Q4_K_M...")
    conv_cmd = [
        sys.executable,
        str(root / "quantization" / "convert_gguf.py"),
        "--hf-dir", str(hf_dir),
        "--out-dir", str(out_dir),
        "--model-name", "qwen2.5-3b-instruct",
        "--convert-script", str(convert_script),
        "--quantize-bin", str(quantize_bin),
        "--outtype", "f16",
        "--quants", "Q8_0", "Q4_K_M",
        "--manifest-out", str(manifest_out),
    ]
    subprocess.run(conv_cmd, check=True)

    report = json.loads(manifest_out.read_text(encoding="utf-8"))
    for qname, info in report["artifacts"].items():
        size_bytes = info["bytes"]
        info["gb_si"] = round(size_bytes / (1000 ** 3), 4)
        info["mib"] = round(size_bytes / (1024 ** 2), 2)

    checksum_lines = []
    for qname in ["F16", "Q8_0", "Q4_K_M"]:
        info = report["artifacts"][qname]
        fname = Path(info["path"]).name
        checksum_lines.append(f"{info['sha256']}  {fname}")
    checksums_path = out_dir / "checksums.sha256"
    checksums_path.write_text("\n".join(checksum_lines) + "\n", encoding="utf-8")

    smoke_results = {}
    if not args.skip_smoke:
        print("[4/4] Running llama-cli load & generation smoke check on Q8_0 and Q4_K_M...")
        for qname in ["Q8_0", "Q4_K_M"]:
            q_path = Path(report["artifacts"][qname]["path"])
            smoke_results[qname] = run_smoke_inference(cli_bin, q_path)
            print(f"  {qname}: OK ({q_path.name})")

    try:
        import gguf as gguf_pkg
        gguf_ver = getattr(gguf_pkg, "__version__", "unknown")
    except Exception:
        gguf_ver = "unknown"

    cfg_raw = json.loads((hf_dir / "config.json").read_text(encoding="utf-8"))
    enriched = {
        "task_id": "P1-01",
        "owner": "Phúc",
        "source_model": {
            "repo_id": repo_id,
            "revision": revision,
            "license": primary["license"],
            "hf_files_verified": True,
            "verified_file_count": len(verified_hf),
        },
        "config_parameters": {
            "architectures": cfg_raw.get("architectures"),
            "model_type": cfg_raw.get("model_type"),
            "num_hidden_layers": cfg_raw.get("num_hidden_layers"),
            "num_attention_heads": cfg_raw.get("num_attention_heads"),
            "num_key_value_heads": cfg_raw.get("num_key_value_heads"),
            "hidden_size": cfg_raw.get("hidden_size"),
            "head_dim": cfg_raw.get("hidden_size") // cfg_raw.get("num_attention_heads"),
            "intermediate_size": cfg_raw.get("intermediate_size"),
            "vocab_size": cfg_raw.get("vocab_size"),
            "max_position_embeddings": cfg_raw.get("max_position_embeddings"),
            "tie_word_embeddings": cfg_raw.get("tie_word_embeddings"),
            "torch_dtype": cfg_raw.get("torch_dtype"),
        },
        "tool_versions": {
            "llama_cpp_tag": manifest_in["quantization_toolchains"]["cpu_gguf"]["pinned_tag"],
            "llama_cpp_commit": manifest_in["quantization_toolchains"]["cpu_gguf"]["pinned_commit"],
            "python": platform.python_version(),
            "gguf_python": gguf_ver,
            "host_os": f"{platform.system()} {platform.release()} ({platform.machine()})",
        },
        "timestamp_utc": report["timestamp_utc"],
        "checksums_file": str(checksums_path),
        "artifacts": report["artifacts"],
        "inference_smoke": smoke_results,
        "convert_log_tail": report.get("convert_log_tail", []),
    }
    manifest_out.write_text(json.dumps(enriched, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"P1-01 complete -> {manifest_out}")
    print(f"Checksums file -> {checksums_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
