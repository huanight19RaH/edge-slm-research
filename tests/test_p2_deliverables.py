"""Tests for Phuc's Phase 2 deliverables (P2-01 calibration dataset & P2-03 RKLLM quantization)."""

import hashlib
import json
import re
from collections import Counter
from pathlib import Path

from p2.quantization.build_p2_01_calibration import (
    CALIBRATION_ITEMS,
    check_evaluation_disjointness,
    word_ngrams,
)
from p2.quantization.run_p2_03_rkllm import build_convert_command

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_p2_01_calibration_dataset_schema_balance_and_sha256() -> None:
    dataset_path = REPO_ROOT / "p2" / "datasets" / "calibration_p2_v1.json"
    manifest_path = REPO_ROOT / "p2" / "results" / "p2_01_calibration_manifest.json"

    rows = json.loads(dataset_path.read_text(encoding="utf-8"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    assert isinstance(rows, list)
    assert len(rows) == 64
    assert len(CALIBRATION_ITEMS) == 64

    for row in rows:
        assert set(row.keys()) == {"input", "target"}
        assert "<|im_start|>user\n" in row["input"]
        assert "<|im_start|>assistant\n" in row["input"]
        assert row["target"].strip()

    assert manifest["sample_count"] == 64
    assert manifest["dataset_bytes"] == dataset_path.stat().st_size
    assert manifest["dataset_sha256"] == hashlib.sha256(dataset_path.read_bytes()).hexdigest()
    assert manifest["distribution"]["by_language"] == {"vi": 32, "en": 32}
    assert manifest["distribution"]["by_task_type"] == {
        "reasoning_analysis": 16,
        "technical_qa": 16,
        "summarization": 16,
        "structured_instruction": 16,
    }
    assert manifest["distribution"]["domain_count"] == 16
    assert len({r["target"] for r in rows}) == 64


def test_p2_01_calibration_disjoint_from_all_evaluation_datasets() -> None:
    audit_rows = [{"raw_prompt": item["prompt"], "target": item["target"]} for item in CALIBRATION_ITEMS]
    eval_paths = [
        REPO_ROOT / "datasets" / "evaluation_dataset.jsonl",
        REPO_ROOT / "datasets" / "evaluation_dataset_en.jsonl",
    ]
    audit = check_evaluation_disjointness(audit_rows, eval_paths, ngram_sizes=(6, 10))
    assert audit["status"] == "PASSED_ZERO_NGRAM_OVERLAP"
    assert audit["overlap_count"] == 0

    # Negative check: verify overlap detector catches an actual 10-word copy if injected
    first_eval = json.loads(eval_paths[0].read_text(encoding="utf-8").splitlines()[0])
    assert len(word_ngrams(first_eval["prompt"], 10)) > 0
    bad_rows = audit_rows + [{"raw_prompt": first_eval["prompt"], "target": "test"}]
    try:
        check_evaluation_disjointness(bad_rows, [eval_paths[0]], ngram_sizes=(10,))
    except ValueError as exc:
        assert "overlap" in str(exc).lower()
    else:
        raise AssertionError("Expected check_evaluation_disjointness to reject overlapping prompt")


def test_p2_03_w4a16_blocker_and_3b_manifest_consistency() -> None:
    blocker = json.loads((REPO_ROOT / "p2" / "results" / "p2_03_w4a16_blocker.json").read_text(encoding="utf-8"))
    assert blocker["requested_dtype"] == "w4a16"
    assert blocker["target_platform"] == "rk3588"
    assert blocker["guardrail_exit_code"] == 3
    assert blocker["guardrail_blocked"] is True

    guardrail_log = (REPO_ROOT / "p2" / "results" / "p2_03_w4a16_guardrail.txt").read_text(encoding="utf-8")
    assert "exit_code=3" in guardrail_log
    assert "[BLOCKER]" in guardrail_log

    man = json.loads((REPO_ROOT / "p2" / "results" / "p2_03_rkllm_3b_manifest.json").read_text(encoding="utf-8"))
    assert man["source_model"]["revision"] == "aa8e72537993ba99e69dfaafa59ed015b17504d1"
    artifacts = man["rkllm_3b_artifacts"]
    assert set(artifacts.keys()) == {"w8a8", "w8a8_g256", "w8a8_g128"}
    assert artifacts["w8a8"]["board_deployment_status"] == "ACCEPTED_WORKING_ON_BOARD"
    assert artifacts["w8a8_g256"]["board_deployment_status"] == "ACCEPTED_WORKING_ON_BOARD"
    assert artifacts["w8a8_g128"]["board_deployment_status"] == "HOST_CONVERTED_BOARD_INIT_FAILED_IOVA"

    # Cross-check SHA256s in p2 manifest against underlying converted manifests and checksums.sha256
    checksum_text = (REPO_ROOT / "p2" / "results" / "checksums.sha256").read_text(encoding="utf-8")
    results_md = (REPO_ROOT / "p2" / "results" / "p2_quantization_results.md").read_text(encoding="utf-8")
    for dtype, entry in artifacts.items():
        raw_manifest = json.loads((REPO_ROOT / entry["evidence_manifest"]).read_text(encoding="utf-8"))
        assert entry["sha256"] == raw_manifest["sha256"]
        assert entry["bytes"] == raw_manifest["bytes"]
        assert entry["sha256"] in checksum_text
        assert entry["sha256"] in results_md

    # Verify build_convert_command rejects w4a16 and keeps rk3588 pinned parameters for w8a8/w8a8_g256
    cmd = build_convert_command(
        REPO_ROOT,
        Path("/tmp/model"),
        Path("/tmp/out"),
        REPO_ROOT / "p2" / "datasets" / "calibration_p2_v1.json",
        "w8a8_g256",
    )
    assert cmd[cmd.index("--platform") + 1] == "rk3588"
    assert cmd[cmd.index("--dtype") + 1] == "w8a8_g256"
    try:
        build_convert_command(REPO_ROOT, Path("/tmp/model"), Path("/tmp/out"), Path("/tmp/cal.json"), "w4a16")
    except ValueError:
        pass
    else:
        raise AssertionError("Expected build_convert_command to reject w4a16")
