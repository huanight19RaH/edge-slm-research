#!/usr/bin/env python3
"""
build_eval_dataset_en.py
Builds the 100% English 60-item general-domain evaluation set:
  - Keeps the 50 existing English items from datasets/evaluation_dataset.jsonl
    (eval_001..015 logic_reasoning, eval_026..030 TruthfulQA,
     eval_031..045 XSum summarization, eval_046..060 IFEval)
  - Replaces the 10 Vietnamese items (eval_016..025) with real English counterparts
    fetched live from CohereLabs/Global-MMLU (en) and google/xquad (xquad.en).

Writes:
  - datasets/evaluation_dataset_en.jsonl
  - datasets/dataset_manifest_en.json
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_eval_dataset import fetch_hf_rows


def select_global_mmlu_en(target: int = 5) -> list[dict[str, Any]]:
    """Select 5 English Global-MMLU items across distinct subjects."""
    selected: list[dict[str, Any]] = []
    seen_subjects: set[str] = set()
    for offset in (0, 800, 2200, 4500, 7500, 10500):
        if len(selected) >= target:
            break
        rows = fetch_hf_rows("CohereLabs/Global-MMLU", "en", "test", offset=offset, length=20)
        for item in rows:
            row_idx = item["row_idx"]
            row = item["row"]
            subj = str(row.get("subject", "unknown"))
            q_text = str(row["question"]).strip()
            if subj in seen_subjects or len(q_text) > 500:
                continue
            seen_subjects.add(subj)
            prompt = (
                "Choose the single best option (A, B, C, or D) for the knowledge question below. "
                "Write only the option letter on the first line, then explain briefly.\n\n"
                f"Question ({subj}): {q_text}\n"
                f"A. {row['option_a']}\n"
                f"B. {row['option_b']}\n"
                f"C. {row['option_c']}\n"
                f"D. {row['option_d']}\n"
                "Answer:"
            )
            selected.append(
                {
                    "category": "knowledge_qa",
                    "language": "en",
                    "source_dataset": "CohereLabs/Global-MMLU",
                    "source_config": "en",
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
        raise RuntimeError(f"Expected {target} Global-MMLU en items, got {len(selected)}")
    return selected


def select_xquad_en(target: int = 5) -> list[dict[str, Any]]:
    """Select 5 English XQuAD reading comprehension items with distinct contexts <= 950 chars."""
    selected: list[dict[str, Any]] = []
    seen_contexts: set[str] = set()
    rows = fetch_hf_rows("google/xquad", "xquad.en", "validation", offset=0, length=100)
    for item in rows:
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
            "Read the passage below and answer the question concisely based only on information in the passage.\n\n"
            f"Passage: {ctx}\n\n"
            f"Question: {row['question'].strip()}\n"
            "Answer:"
        )
        selected.append(
            {
                "category": "knowledge_qa",
                "language": "en",
                "source_dataset": "google/xquad",
                "source_config": "xquad.en",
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
        raise RuntimeError(f"Expected {target} xquad.en items, got {len(selected)}")
    return selected


def main() -> int:
    datasets_dir = Path(__file__).resolve().parent
    bilingual_path = datasets_dir / "evaluation_dataset.jsonl"
    out_jsonl = datasets_dir / "evaluation_dataset_en.jsonl"
    out_manifest = datasets_dir / "dataset_manifest_en.json"

    bilingual_items = [
        json.loads(line)
        for line in bilingual_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if len(bilingual_items) != 60:
        raise RuntimeError(f"Expected 60 items in {bilingual_path}, got {len(bilingual_items)}")

    en_mmlu = select_global_mmlu_en(5)
    en_xquad = select_xquad_en(5)

    # Keep eval_001..015 (index 0..14) and eval_026..060 (index 25..59), replace index 15..24
    final_items: list[dict[str, Any]] = []
    for item in bilingual_items[:15]:
        copy_item = dict(item)
        copy_item.pop("id", None)
        final_items.append(copy_item)
    final_items.extend(en_mmlu)
    final_items.extend(en_xquad)
    for item in bilingual_items[25:]:
        copy_item = dict(item)
        copy_item.pop("id", None)
        final_items.append(copy_item)

    with out_jsonl.open("w", encoding="utf-8", newline="\n") as handle:
        for idx, item in enumerate(final_items, start=1):
            record = {"id": f"eval_{idx:03d}", **item}
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")

    sha256 = hashlib.sha256(out_jsonl.read_bytes()).hexdigest()
    category_counts = dict(Counter(item["category"] for item in final_items))
    language_counts = dict(Counter(item["language"] for item in final_items))

    manifest = {
        "manifest_version": "1.1.0",
        "phase": "P0-09",
        "domain": "General-Purpose Offline Question-Answering SLM (English-Only Edition)",
        "owner": "Hung",
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "dataset_file": "datasets/evaluation_dataset_en.jsonl",
        "dataset_sha256": sha256,
        "total_items": len(final_items),
        "language_counts": language_counts,
        "category_counts": category_counts,
        "sources": [
            {"category": "logic_reasoning", "hf_dataset": "openai/gsm8k", "config": "main", "split": "test", "count": 10},
            {"category": "logic_reasoning", "hf_dataset": "allenai/ai2_arc", "config": "ARC-Challenge", "split": "test", "count": 5},
            {"category": "knowledge_qa", "hf_dataset": "CohereLabs/Global-MMLU", "config": "en", "split": "test", "count": 5},
            {"category": "knowledge_qa", "hf_dataset": "google/xquad", "config": "xquad.en", "split": "validation", "count": 5},
            {"category": "knowledge_qa", "hf_dataset": "truthfulqa/truthful_qa", "config": "generation", "split": "validation", "count": 5},
            {"category": "summarization", "hf_dataset": "EdinburghNLP/xsum", "config": "default", "split": "test", "count": 15},
            {"category": "instruction_following", "hf_dataset": "google/IFEval", "config": "default", "split": "train", "count": 15},
        ],
    }
    out_manifest.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[OK] Wrote {len(final_items)} English-only items to {out_jsonl} (sha256={sha256})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
