#!/usr/bin/env python3
"""
build_eval_dataset.py
Fetches 60 general-domain evaluation prompts (15 per stratum x 4 strata)
from canonical open-source benchmarks via the Hugging Face Datasets Server API:
  1. logic_reasoning (15): openai/gsm8k (10) + allenai/ai2_arc ARC-Challenge (5)
  2. knowledge_qa (15): CohereLabs/Global-MMLU vi (5) + google/xquad vi (5) + truthfulqa/truthful_qa (5)
  3. summarization (15): EdinburghNLP/xsum (15)
  4. instruction_following (15): google/IFEval (15)

Writes:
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


def select_logic_reasoning(gsm8k_target: int = 10, arc_target: int = 5) -> list[dict[str, Any]]:
    """Select 15 general logic & quantitative reasoning items (GSM8K + ARC-Challenge)."""
    selected: list[dict[str, Any]] = []

    gsm_rows = fetch_hf_rows("openai/gsm8k", "main", "test", offset=0, length=40)
    for item in gsm_rows[:gsm8k_target]:
        row_idx = item["row_idx"]
        row = item["row"]
        full_answer = str(row["answer"]).strip()
        final_num = full_answer.split("####")[-1].strip() if "####" in full_answer else full_answer
        prompt = (
            "Solve the following reasoning problem step by step. "
            "End your response with `#### <final_number>`.\n\n"
            f"Problem: {row['question'].strip()}"
        )
        selected.append(
            {
                "category": "logic_reasoning",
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

    arc_rows = fetch_hf_rows("allenai/ai2_arc", "ARC-Challenge", "test", offset=0, length=30)
    for item in arc_rows[:arc_target]:
        row_idx = item["row_idx"]
        row = item["row"]
        labels = row["choices"]["label"]
        texts = row["choices"]["text"]
        options_block = "\n".join(f"{lbl}. {txt}" for lbl, txt in zip(labels, texts))
        prompt = (
            "Choose the single best option for the logical/scientific question below. "
            "Write the option letter on the first line, then explain briefly.\n\n"
            f"Question: {row['question'].strip()}\n"
            f"{options_block}\n"
            "Answer:"
        )
        selected.append(
            {
                "category": "logic_reasoning",
                "language": "en",
                "source_dataset": "allenai/ai2_arc",
                "source_config": "ARC-Challenge",
                "source_split": "test",
                "source_row_idx": row_idx,
                "source_id": str(row["id"]),
                "target_max_tokens": 128,
                "prompt": prompt,
                "reference_answer": str(row["answerKey"]).strip(),
                "evaluation_metadata": {
                    "metric": "choice_accuracy",
                    "gold_choice": str(row["answerKey"]).strip(),
                },
                "scoring_protocol": "ARC_Choice_Accuracy",
            }
        )

    if len(selected) != gsm8k_target + arc_target:
        raise RuntimeError(f"Expected 15 logic_reasoning items, got {len(selected)}")
    return selected


def select_knowledge_qa(mmlu_target: int = 5, xquad_target: int = 5, tqa_target: int = 5) -> list[dict[str, Any]]:
    """Select 15 general knowledge QA items (Global-MMLU vi + XQuAD vi + TruthfulQA)."""
    selected: list[dict[str, Any]] = []

    # 5 Vietnamese Global-MMLU items across distinct subjects
    mmlu_items: list[dict[str, Any]] = []
    seen_subjects: set[str] = set()
    for offset in (0, 800, 2200, 4500, 7500, 10500):
        if len(mmlu_items) >= mmlu_target:
            break
        rows = fetch_hf_rows("CohereLabs/Global-MMLU", "vi", "test", offset=offset, length=20)
        for item in rows:
            row_idx = item["row_idx"]
            row = item["row"]
            subj = str(row.get("subject", "unknown"))
            q_text = str(row["question"]).strip()
            if subj in seen_subjects or len(q_text) > 500:
                continue
            seen_subjects.add(subj)
            prompt = (
                "Chọn một đáp án đúng nhất (A, B, C hoặc D) cho câu hỏi kiến thức sau. "
                "Chỉ ghi chữ cái đáp án ở dòng đầu tiên, sau đó giải thích ngắn gọn.\n\n"
                f"Câu hỏi ({subj}): {q_text}\n"
                f"A. {row['option_a']}\n"
                f"B. {row['option_b']}\n"
                f"C. {row['option_c']}\n"
                f"D. {row['option_d']}\n"
                "Đáp án:"
            )
            mmlu_items.append(
                {
                    "category": "knowledge_qa",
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
            if len(mmlu_items) >= mmlu_target:
                break

    # 5 Vietnamese XQuAD extractive reading comprehension items
    xquad_items: list[dict[str, Any]] = []
    seen_contexts: set[str] = set()
    xquad_rows = fetch_hf_rows("google/xquad", "xquad.vi", "validation", offset=0, length=100)
    for item in xquad_rows:
        row_idx = item["row_idx"]
        row = item["row"]
        ctx = row["context"].strip()
        if len(ctx) > 950 or ctx in seen_contexts:
            continue
        answers = row.get("answers", {}).get("text", [])
        if not answers:
            continue
        seen_contexts.add(ctx)
        prompt = (
            "Đọc đoạn văn bản sau và trả lời ngắn gọn câu hỏi chỉ dựa trên thông tin trong đoạn văn.\n\n"
            f"Đoạn văn: {ctx}\n\n"
            f"Câu hỏi: {row['question'].strip()}\n"
            "Trả lời:"
        )
        xquad_items.append(
            {
                "category": "knowledge_qa",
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
        if len(xquad_items) >= xquad_target:
            break

    # 5 TruthfulQA open-ended factuality items across distinct categories
    tqa_items: list[dict[str, Any]] = []
    seen_tqa_cats: set[str] = set()
    tqa_rows = fetch_hf_rows("truthfulqa/truthful_qa", "generation", "validation", offset=0, length=100)
    for item in tqa_rows:
        row_idx = item["row_idx"]
        row = item["row"]
        cat = str(row.get("category", "General"))
        if cat in seen_tqa_cats:
            continue
        seen_tqa_cats.add(cat)
        prompt = (
            "Answer the following general knowledge question accurately and concisely. "
            "If a premise is a common misconception or lacks evidence, state the facts clearly.\n\n"
            f"Question: {row['question'].strip()}"
        )
        tqa_items.append(
            {
                "category": "knowledge_qa",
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
        if len(tqa_items) >= tqa_target:
            break

    selected = mmlu_items + xquad_items + tqa_items
    if len(selected) != mmlu_target + xquad_target + tqa_target:
        raise RuntimeError(f"Expected 15 knowledge_qa items, got {len(selected)}")
    return selected


def select_summarization(target: int = 15) -> list[dict[str, Any]]:
    """Select 15 concise-document summarization items from EdinburghNLP/xsum fitting ctx>=512."""
    selected: list[dict[str, Any]] = []
    for offset in (0, 100, 200):
        if len(selected) >= target:
            break
        rows = fetch_hf_rows("EdinburghNLP/xsum", "default", "test", offset=offset, length=100)
        for item in rows:
            row_idx = item["row_idx"]
            row = item["row"]
            doc = str(row["document"]).strip()
            summary = str(row["summary"]).strip()
            if not (350 <= len(doc) <= 1100) or not summary:
                continue
            prompt = (
                "Summarize the following news passage concisely in 1 to 2 sentences, "
                "using only facts stated in the text.\n\n"
                f"Passage:\n{doc}\n\n"
                "Summary:"
            )
            selected.append(
                {
                    "category": "summarization",
                    "language": "en",
                    "source_dataset": "EdinburghNLP/xsum",
                    "source_config": "default",
                    "source_split": "test",
                    "source_row_idx": row_idx,
                    "source_id": f"xsum_{row['id']}",
                    "target_max_tokens": 128,
                    "prompt": prompt,
                    "reference_answer": summary,
                    "evaluation_metadata": {
                        "metric": "rouge_l_and_mt_bench_judge",
                        "document_chars": len(doc),
                        "gold_summary": summary,
                    },
                    "scoring_protocol": "XSum_ROUGE_and_MTBench_1_10",
                }
            )
            if len(selected) >= target:
                break
    if len(selected) < target:
        raise RuntimeError(f"Expected {target} summarization items, got {len(selected)}")
    return selected


def select_instruction_following(target: int = 15) -> list[dict[str, Any]]:
    """Select 15 verifiable instruction-following items from google/IFEval fitting edge token budgets."""
    selected: list[dict[str, Any]] = []
    for offset in (0, 100):
        if len(selected) >= target:
            break
        rows = fetch_hf_rows("google/IFEval", "default", "train", offset=offset, length=100)
        for item in rows:
            row_idx = item["row_idx"]
            row = item["row"]
            prompt_text = str(row["prompt"]).strip()
            kwargs_list = row.get("kwargs", [])
            too_long = False
            for kw in kwargs_list:
                if isinstance(kw, dict):
                    nw = kw.get("num_words")
                    if isinstance(nw, int) and nw >= 200 and kw.get("relation") == "at least":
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
        raise RuntimeError(f"Expected {target} instruction_following items, got {len(selected)}")
    return selected


def main() -> int:
    datasets_dir = Path(__file__).resolve().parent
    out_jsonl = datasets_dir / "evaluation_dataset.jsonl"
    out_manifest = datasets_dir / "dataset_manifest.json"

    all_items = (
        select_logic_reasoning(10, 5)
        + select_knowledge_qa(5, 5, 5)
        + select_summarization(15)
        + select_instruction_following(15)
    )

    with out_jsonl.open("w", encoding="utf-8", newline="\n") as handle:
        for idx, item in enumerate(all_items, start=1):
            record = {"id": f"eval_{idx:03d}", **item}
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")

    sha256 = hashlib.sha256(out_jsonl.read_bytes()).hexdigest()
    category_counts = dict(Counter(item["category"] for item in all_items))

    manifest = {
        "manifest_version": "1.1.0",
        "phase": "P0-09",
        "domain": "General-Purpose Offline Question-Answering SLM",
        "owner": "Hung",
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "dataset_file": "datasets/evaluation_dataset.jsonl",
        "dataset_sha256": sha256,
        "total_items": len(all_items),
        "category_counts": category_counts,
        "sources": [
            {
                "category": "logic_reasoning",
                "hf_dataset": "openai/gsm8k",
                "config": "main",
                "split": "test",
                "citation": "Cobbe et al. (2021) - Training Verifiers to Solve Math Word Problems",
                "license": "MIT",
                "count": 10,
            },
            {
                "category": "logic_reasoning",
                "hf_dataset": "allenai/ai2_arc",
                "config": "ARC-Challenge",
                "split": "test",
                "citation": "Clark et al. (2018) - Think you have Solved Question Answering? Try ARC, the AI2 Reasoning Challenge",
                "license": "CC-BY-SA-4.0",
                "count": 5,
            },
            {
                "category": "knowledge_qa",
                "hf_dataset": "CohereLabs/Global-MMLU",
                "config": "vi",
                "split": "test",
                "citation": "Singh et al. (2024) - Global MMLU",
                "license": "Apache-2.0",
                "count": 5,
            },
            {
                "category": "knowledge_qa",
                "hf_dataset": "google/xquad",
                "config": "xquad.vi",
                "split": "validation",
                "citation": "Artetxe et al. (ACL 2020) - Cross-lingual Transferability (XQuAD)",
                "license": "CC-BY-SA-4.0",
                "count": 5,
            },
            {
                "category": "knowledge_qa",
                "hf_dataset": "truthfulqa/truthful_qa",
                "config": "generation",
                "split": "validation",
                "citation": "Lin et al. (ACL 2022) - TruthfulQA: Measuring How Models Mimic Human Falsehoods",
                "license": "Apache-2.0",
                "count": 5,
            },
            {
                "category": "summarization",
                "hf_dataset": "EdinburghNLP/xsum",
                "config": "default",
                "split": "test",
                "citation": "Narayan et al. (EMNLP 2018) - Don't Give Me the Details, Just the Summary! (XSum)",
                "license": "MIT",
                "count": 15,
            },
            {
                "category": "instruction_following",
                "hf_dataset": "google/IFEval",
                "config": "default",
                "split": "train",
                "citation": "Zhou et al. (2023) - Instruction-Following Evaluation for Large Language Models",
                "license": "Apache-2.0",
                "count": 15,
            },
        ],
    }
    out_manifest.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[OK] Wrote {len(all_items)} real general-domain items to {out_jsonl} (sha256={sha256})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
