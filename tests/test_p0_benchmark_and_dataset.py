"""Unit and schema smoke tests for Hưng Phase 0 deliverables (P0-06, P0-09, P0-12)."""

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

from benchmarks.benchmark_runner import (
    load_jsonl_dataset,
    main as runner_main,
    parse_llamacpp_metrics,
    parse_rkllm_metrics,
    validate_record_against_schema,
)

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_evaluation_dataset_has_60_general_domain_prompts() -> None:
    dataset_path = REPO_ROOT / "datasets" / "evaluation_dataset.jsonl"
    manifest_path = REPO_ROOT / "datasets" / "dataset_manifest.json"
    items = load_jsonl_dataset(dataset_path)
    assert len(items) == 60

    ids = [item["id"] for item in items]
    assert len(set(ids)) == 60

    categories = Counter(item["category"] for item in items)
    expected_categories = {
        "logic_reasoning": 15,
        "knowledge_qa": 15,
        "summarization": 15,
        "instruction_following": 15,
    }
    assert dict(categories) == expected_categories

    for item in items:
        assert item["prompt"].strip()
        assert item["source_dataset"]
        assert isinstance(item["source_row_idx"], int)
        assert item["scoring_protocol"]
        assert isinstance(item["evaluation_metadata"], dict)

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    actual_sha = hashlib.sha256(dataset_path.read_bytes()).hexdigest()
    assert manifest["total_items"] == 60
    assert manifest["dataset_sha256"] == actual_sha


def test_evaluation_dataset_en_has_60_english_only_prompts() -> None:
    dataset_path = REPO_ROOT / "datasets" / "evaluation_dataset_en.jsonl"
    manifest_path = REPO_ROOT / "datasets" / "dataset_manifest_en.json"
    items = load_jsonl_dataset(dataset_path)
    assert len(items) == 60
    assert all(item["language"] == "en" for item in items)

    categories = Counter(item["category"] for item in items)
    assert dict(categories) == {
        "logic_reasoning": 15,
        "knowledge_qa": 15,
        "summarization": 15,
        "instruction_following": 15,
    }

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    actual_sha = hashlib.sha256(dataset_path.read_bytes()).hexdigest()
    assert manifest["total_items"] == 60
    assert manifest["dataset_sha256"] == actual_sha


def test_parse_llamacpp_real_smoke_snippet() -> None:
    sample_stdout = """
    [ Prompt: 90.9 t/s | Generation: 41.8 t/s ]
    """
    parsed = parse_llamacpp_metrics(sample_stdout, "")
    assert parsed["prefill_tokens_per_sec"] == 90.9
    assert parsed["decode_tokens_per_sec"] == 41.8


def test_parse_rkllm_real_smoke_snippet() -> None:
    sample_stdout = """
    I rkllm:  Model init time (ms)  755.45
    I rkllm:  Prefill       92.75            47        1.97                     506.71
    I rkllm:  Generate      2381.35          63        37.80                    26.46
    I rkllm:  Peak Memory Usage (MB)
    I rkllm:  816.64
    """
    parsed, peak_mb = parse_rkllm_metrics(sample_stdout, "")
    assert parsed["model_init_ms"] == 755.45
    assert parsed["ttft_ms"] is None
    assert parsed["prefill_ms"] == 92.75
    assert parsed["prompt_tokens"] == 47
    assert parsed["prefill_tokens_per_sec"] == 506.71
    assert parsed["generated_tokens"] == 63
    assert parsed["decode_tokens_per_sec"] == 26.46
    assert peak_mb == 816.64


def test_benchmark_runner_dry_run_produces_schema_valid_outputs(tmp_path: Path) -> None:
    out_json = tmp_path / "sample.json"
    out_csv = tmp_path / "sample.csv"
    rc = runner_main(
        [
            "--backend",
            "dry-run",
            "--max-prompts",
            "4",
            "--warmup",
            "--output-json",
            str(out_json),
            "--output-csv",
            str(out_csv),
        ]
    )
    assert rc == 0

    schema = json.loads((REPO_ROOT / "configs" / "result_schema.json").read_text(encoding="utf-8"))
    records = json.loads(out_json.read_text(encoding="utf-8"))
    assert len(records) == 4
    assert records[0]["is_warmup"] is True
    assert records[1]["is_warmup"] is False
    for rec in records:
        assert rec["is_dry_run"] is True
        assert validate_record_against_schema(rec, schema) == []

    with out_csv.open("r", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 4
