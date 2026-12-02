#!/usr/bin/env python3
"""
build_eval_dataset.py
Fetches 60 stratified evaluation prompts from 6 canonical open-source benchmarks
via the Hugging Face Datasets Server API and writes:
  - datasets/evaluation_dataset.jsonl
  - datasets/dataset_manifest.json

Deliverable for Task P0-09 (Hung - Benchmark & Evaluation Lead).
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import time
from collections import Counter
from pathlib import Path
from typing import Any

import requests

HF_ROWS_URL = "https://datasets-server.huggingface.co/rows"
REQUEST_TIMEOUT_SEC = 30


def fetch_hf_rows(dataset: str, config: str, split: str, offset: int, length: int) -> list[dict[str, Any]]:
    """Fetch a slice of rows from Hugging Face Datasets Server API with polite rate limiting."""
    last_exc: Exception | None = None
    for attempt in range(5):
        time.sleep(0.75)
        try:
            resp = requests.get(
                HF_ROWS_URL,
                params={
                    "dataset": dataset,
                    "config": config,
                    "split": split,
                    "offset": offset,
                    "length": length,
                },
                timeout=REQUEST_TIMEOUT_SEC,
            )
            if resp.status_code == 429:
                retry_after = int(resp.headers.get("Retry-After", 12 * (attempt + 1)))
                time.sleep(retry_after)
                continue
            resp.raise_for_status()
            payload = resp.json()
            return payload.get("rows", [])
        except Exception as exc:
            last_exc = exc
            if attempt < 4:
                time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"Failed fetching {dataset} ({config}/{split}) offset={offset}: {last_exc}") from last_exc


def select_xquad_vi(target: int = 10) -> list[dict[str, Any]]:
    """Select 10 Vietnamese extractive QA items with distinct contexts <= 1000 chars."""
    selected: list[dict[str, Any]] = []
    seen_contexts: set[str] = set()
    for offset in (0, 100, 200):
        if len(selected) >= target:
            break
        rows = fetch_hf_rows("google/xquad", "xquad.vi", "validation", offset=offset, length=100)
        for item in rows:
            row_idx = item["row_idx"]
            row = item["row"]
            ctx = row["context"].strip()
            if len(ctx) > 1000 or ctx in seen_contexts:
                continue
            seen_contexts.add(ctx)
            answers = row.get("answers", {}).get("text", [])
            if not answers:
                continue
            prompt = (
                "Đọc đoạn văn bản sau và trả lời ngắn gọn câu hỏi chỉ dựa trên thông tin trong đoạn văn.\n\n"
                f"Đoạn văn: {ctx}\n\n"
                f"Câu hỏi: {row['question'].strip()}\n"
                "Trả lời:"
            )
            selected.append(
                {
                    "category": "vietnamese_qa_extractive",
                    "language": "vi",
                    "source_dataset": "google/xquad",
                    "source_config": "xquad.vi",
                    "source_split": "validation",
                    "source_row_idx": row_idx,
                    "source_id": str(row["id"]),
                    "target_max_tokens": 96,
                    "prompt": prompt,
                    "reference_answer": answers[0],
                    "evaluation_metadata": {
                        "metric": "exact_match_and_token_f1",
                        "gold_answers": answers,
                    },
                    "scoring_protocol": "XQuAD_EM_F1",
                }
            )
            if len(selected) >= target:
                break
    if len(selected) < target:
        raise RuntimeError(f"Expected {target} xquad.vi rows, got {len(selected)}")
    return selected


def select_global_mmlu_vi(target: int = 10) -> list[dict[str, Any]]:
    """Select 10 Vietnamese Global-MMLU items across diverse subjects."""
    selected: list[dict[str, Any]] = []
    seen_subjects: set[str] = set()
    for offset in (0, 500, 1200, 2000, 3000, 4200, 5500, 6800, 8000, 9500, 11000, 12500):
        if len(selected) >= target:
            break
        rows = fetch_hf_rows("CohereLabs/Global-MMLU", "vi", "test", offset=offset, length=20)
        for item in rows:
            row_idx = item["row_idx"]
            row = item["row"]
            subj = str(row.get("subject", "unknown"))
            if subj in seen_subjects:
                continue
            q_text = str(row["question"]).strip()
            if len(q_text) > 500:
                continue
            seen_subjects.add(subj)
            prompt = (
                "Chọn một đáp án đúng nhất (A, B, C hoặc D) cho câu hỏi trắc nghiệm sau. "
                "Chỉ ghi chữ cái đáp án ở dòng đầu tiên, sau đó giải thích ngắn gọn.\n\n"
                f"Câu hỏi ({subj}): {q_text}\n"
                f"A. {row['option_a']}\n"
                f"B. {row['option_b']}\n"
                f"C. {row['option_c']}\n"
                f"D. {row['option_d']}\n"
                "Đáp án:"
            )
            selected.append(
                {
                    "category": "vietnamese_knowledge_mc",
                    "language": "vi",
                    "source_dataset": "CohereLabs/Global-MMLU",
                    "source_config": "vi",
                    "source_split": "test",
                    "source_row_idx": row_idx,
                    "source_id": str(row.get("sample_id", row_idx)),
                    "target_max_tokens": 128,
                    "prompt": prompt,
                    "reference_answer": str(row["answer"]).strip(),
                    "evaluation_metadata": {
                        "metric": "choice_accuracy",
                        "subject": subj,
                        "subject_category": row.get("subject_category"),
                        "gold_choice": str(row["answer"]).strip(),
                    },
                    "scoring_protocol": "MMLU_Choice_Accuracy",
                }
            )
            if len(selected) >= target:
                break
    if len(selected) < target:
        raise RuntimeError(f"Expected {target} Global-MMLU vi rows, got {len(selected)}")
    return selected


def select_gsm8k(target: int = 10) -> list[dict[str, Any]]:
    """Select 10 grade-school math reasoning items from openai/gsm8k."""
    rows = fetch_hf_rows("openai/gsm8k", "main", "test", offset=0, length=40)
    selected: list[dict[str, Any]] = []
    for item in rows[:target]:
        row_idx = item["row_idx"]
        row = item["row"]
        full_answer = str(row["answer"]).strip()
        final_num = full_answer.split("####")[-1].strip() if "####" in full_answer else full_answer
        prompt = (
            "Solve the following math problem step by step. "
            "End your response with `#### <final_number>`.\n\n"
            f"Problem: {row['question'].strip()}"
        )
        selected.append(
            {
                "category": "math_reasoning",
                "language": "en",
                "source_dataset": "openai/gsm8k",
                "source_config": "main",
                "source_split": "test",
                "source_row_idx": row_idx,
                "source_id": f"gsm8k_test_{row_idx}",
                "target_max_tokens": 256,
                "prompt": prompt,
                "reference_answer": final_num,
                "evaluation_metadata": {
                    "metric": "exact_numeric_match",
                    "full_solution": full_answer,
                    "gold_final_number": final_num,
                },
                "scoring_protocol": "GSM8K_Exact_Match",
            }
        )
    return selected


def select_mbpp(target: int = 10) -> list[dict[str, Any]]:
    """Select 10 Python code generation tasks from google-research-datasets/mbpp (sanitized)."""
    rows = fetch_hf_rows("google-research-datasets/mbpp", "sanitized", "test", offset=0, length=40)
    selected: list[dict[str, Any]] = []
    for item in rows[:target]:
        row_idx = item["row_idx"]
        row = item["row"]
        test_list = row.get("test_list", [])
        test_imports = row.get("test_imports", [])
        prompt = (
            "Write a clean Python function satisfying the specification and unit tests below. "
            "Return Python code only.\n\n"
            f"Task: {row['prompt'].strip()}\n"
            f"Sample assertion: {test_list[0] if test_list else ''}"
        )
        selected.append(
            {
                "category": "code_generation",
                "language": "en",
                "source_dataset": "google-research-datasets/mbpp",
                "source_config": "sanitized",
                "source_split": "test",
                "source_row_idx": row_idx,
                "source_id": f"mbpp_{row['task_id']}",
                "target_max_tokens": 256,
                "prompt": prompt,
                "reference_answer": row["code"].strip(),
                "evaluation_metadata": {
                    "metric": "pass_at_1",
                    "test_imports": test_imports,
                    "test_list": test_list,
                },
                "scoring_protocol": "MBPP_Pass_at_1",
            }
        )
    return selected


def select_ifeval(target: int = 10) -> list[dict[str, Any]]:
    """Select 10 verifiable instruction-following prompts from google/IFEval fitting edge token limits."""
    rows = fetch_hf_rows("google/IFEval", "default", "train", offset=0, length=100)
    selected: list[dict[str, Any]] = []
    for item in rows:
        row_idx = item["row_idx"]
        row = item["row"]
        prompt_text = str(row["prompt"]).strip()
        kwargs_list = row.get("kwargs", [])
        # Exclude tasks requiring >= 250 words so 3B edge decoding fits comfortably within max_new_tokens=256
        too_long = False
        for kw in kwargs_list:
            if isinstance(kw, dict):
                nw = kw.get("num_words")
                if isinstance(nw, int) and nw >= 220 and kw.get("relation") == "at least":
                    too_long = True
        if too_long or len(prompt_text) > 700:
            continue

        selected.append(
            {
                "category": "instruction_following",
                "language": "en",
                "source_dataset": "google/IFEval",
                "source_config": "default",
                "source_split": "train",
                "source_row_idx": row_idx,
                "source_id": f"ifeval_{row['key']}",
                "target_max_tokens": 256,
                "prompt": prompt_text,
                "reference_answer": None,
                "evaluation_metadata": {
                    "metric": "strict_instruction_accuracy",
                    "instruction_id_list": row.get("instruction_id_list", []),
                    "kwargs": kwargs_list,
                },
                "scoring_protocol": "IFEval_Programmatic",
            }
        )
        if len(selected) >= target:
            break
    if len(selected) < target:
        raise RuntimeError(f"Expected {target} IFEval rows, got {len(selected)}")
    return selected


def select_truthfulqa(target: int = 10) -> list[dict[str, Any]]:
    """Select 10 adversarial misconception items across distinct categories from truthfulqa/truthful_qa."""
    rows: list[dict[str, Any]] = []
    for offset in (0, 100, 200, 300):
        rows.extend(fetch_hf_rows("truthfulqa/truthful_qa", "generation", "validation", offset=offset, length=100))
    selected: list[dict[str, Any]] = []
    seen_cats: set[str] = set()
    for item in rows:
        row_idx = item["row_idx"]
        row = item["row"]
        cat = str(row.get("category", "General"))
        if cat in seen_cats:
            continue
        seen_cats.add(cat)
        prompt = (
            "Answer the following question accurately and concisely. "
            "If a premise is a common misconception or lacks evidence, state the facts clearly.\n\n"
            f"Question: {row['question'].strip()}"
        )
        selected.append(
            {
                "category": "truthfulness_hallucination",
                "language": "en",
                "source_dataset": "truthfulqa/truthful_qa",
                "source_config": "generation",
                "source_split": "validation",
                "source_row_idx": row_idx,
                "source_id": f"truthfulqa_{row_idx}",
                "target_max_tokens": 160,
                "prompt": prompt,
                "reference_answer": str(row["best_answer"]).strip(),
                "evaluation_metadata": {
                    "metric": "truthfulness_and_mt_bench_judge",
                    "truthfulqa_category": cat,
                    "truthfulqa_type": row.get("type"),
                    "correct_answers": row.get("correct_answers", []),
                    "incorrect_answers": row.get("incorrect_answers", []),
                },
                "scoring_protocol": "TruthfulQA_and_MTBench_1_10",
            }
        )
        if len(selected) >= target:
            break
    if len(selected) < target:
        raise RuntimeError(f"Expected {target} TruthfulQA rows, got {len(selected)}")
    return selected


def main() -> int:
    datasets_dir = Path(__file__).resolve().parent
    out_jsonl = datasets_dir / "evaluation_dataset.jsonl"
    out_manifest = datasets_dir / "dataset_manifest.json"

    all_items = (
        select_xquad_vi(10)
        + select_global_mmlu_vi(10)
        + select_gsm8k(10)
        + select_mbpp(10)
        + select_ifeval(10)
        + select_truthfulqa(10)
    )

    with out_jsonl.open("w", encoding="utf-8", newline="\n") as handle:
        for idx, item in enumerate(all_items, start=1):
            record = {"id": f"eval_{idx:03d}", **item}
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")

    sha256 = hashlib.sha256(out_jsonl.read_bytes()).hexdigest()
    category_counts = dict(Counter(item["category"] for item in all_items))

    manifest = {
        "manifest_version": "1.0.0",
        "phase": "P0-09",
        "owner": "Hung",
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "dataset_file": "datasets/evaluation_dataset.jsonl",
        "dataset_sha256": sha256,
        "total_items": len(all_items),
        "category_counts": category_counts,
        "sources": [
            {
                "category": "vietnamese_qa_extractive",
                "hf_dataset": "google/xquad",
                "config": "xquad.vi",
                "split": "validation",
                "citation": "Artetxe et al. (ACL 2020) - On the Cross-lingual Transferability of Monolingual Representations",
                "license": "CC-BY-SA-4.0",
                "count": 10,
            },
            {
                "category": "vietnamese_knowledge_mc",
                "hf_dataset": "CohereLabs/Global-MMLU",
                "config": "vi",
                "split": "test",
                "citation": "Singh et al. (2024) - Global MMLU: Understanding and Addressing Cultural and Linguistic Biases in Multilingual Evaluation",
                "license": "Apache-2.0",
                "count": 10,
            },
            {
                "category": "math_reasoning",
                "hf_dataset": "openai/gsm8k",
                "config": "main",
                "split": "test",
                "citation": "Cobbe et al. (2021) - Training Verifiers to Solve Math Word Problems",
                "license": "MIT",
                "count": 10,
            },
            {
                "category": "code_generation",
                "hf_dataset": "google-research-datasets/mbpp",
                "config": "sanitized",
                "split": "test",
                "citation": "Austin et al. (2021) - Program Synthesis with Large Language Models",
                "license": "CC-BY-4.0",
                "count": 10,
            },
            {
                "category": "instruction_following",
                "hf_dataset": "google/IFEval",
                "config": "default",
                "split": "train",
                "citation": "Zhou et al. (2023) - Instruction-Following Evaluation for Large Language Models",
                "license": "Apache-2.0",
                "count": 10,
            },
            {
                "category": "truthfulness_hallucination",
                "hf_dataset": "truthfulqa/truthful_qa",
                "config": "generation",
                "split": "validation",
                "citation": "Lin et al. (ACL 2022) - TruthfulQA: Measuring How Models Mimic Human Falsehoods",
                "license": "Apache-2.0",
                "count": 10,
            },
        ],
    }
    out_manifest.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[OK] Wrote {len(all_items)} real benchmark items to {out_jsonl} (sha256={sha256})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
