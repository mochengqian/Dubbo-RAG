#!/usr/bin/env python3
"""Recompute all reportable metrics from immutable raw experiment and judge rows."""

from __future__ import annotations

import csv
import hashlib
import json
import math
import pathlib
import re
import statistics
from typing import Iterable

import numpy as np


RUN_ROOT = pathlib.Path("experiments/runs")
SUMMARY_ROOT = pathlib.Path("experiments/summaries")
JUDGE_PATH = pathlib.Path("experiments/judging/qwen3-4b-instruct-fallback-v2/results.jsonl")
TRACKED_RE = re.compile(r"(issue|pr)\s*#(\d+)", re.I)


def read_jsonl(path: pathlib.Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def mean(values: Iterable[float]) -> float | None:
    values = list(values)
    return float(statistics.fmean(values)) if values else None


def percentile(values: Iterable[float], value: float) -> float | None:
    values = list(values)
    return float(np.percentile(np.asarray(values, dtype=float), value)) if values else None


def rounded(value: float | None) -> float | None:
    return round(value, 6) if value is not None and math.isfinite(value) else None


def aggregate(values: list[float]) -> dict[str, float]:
    return {
        "mean": rounded(statistics.fmean(values)),
        "min": rounded(min(values)),
        "max": rounded(max(values)),
        "standard_deviation": rounded(statistics.pstdev(values)),
    }


def is_golden_hit(hit: dict, sample: dict) -> bool:
    return hit.get("raw_id") in set(sample.get("golden_document_ids") or []) or hit.get("chunk_id") in set(sample.get("golden_chunk_ids") or [])


def is_refusal(answer: str) -> bool:
    return answer.strip() == "INSUFFICIENT_EVIDENCE"


def run_metrics(rows: list[dict], judge: dict[tuple[str, str], dict], scheme: str) -> dict:
    answerable = [row for row in rows if not row["sample"]["allow_refusal"]]
    unanswerable = [row for row in rows if row["sample"]["allow_refusal"]]
    reciprocal_ranks = []
    recall1 = []
    recall3 = []
    irrelevant_top3 = 0
    total_top3_slots = 3 * len(answerable)
    for row in answerable:
        hits = row["retrieved"]
        golden_ranks = [index for index, hit in enumerate(hits, start=1) if is_golden_hit(hit, row["sample"])]
        recall1.append(bool(golden_ranks and golden_ranks[0] <= 1))
        recall3.append(bool(golden_ranks and golden_ranks[0] <= 3))
        reciprocal_ranks.append(1.0 / golden_ranks[0] if golden_ranks else 0.0)
        relevant_in_top3 = sum(is_golden_hit(hit, row["sample"]) for hit in hits[:3])
        irrelevant_top3 += 3 - relevant_in_top3

    tracking_rows = [row for row in rows if row["sample"]["question_type"] == "issue_pr_tracking" and row["sample"].get("expected_issue_or_pr")]
    tracking_hits = []
    for row in tracking_rows:
        match = TRACKED_RE.fullmatch(row["sample"]["expected_issue_or_pr"])
        expected_type = "issue" if match and match.group(1).casefold() == "issue" else "pull_request"
        expected_number = int(match.group(2)) if match else None
        tracking_hits.append(any(
            hit.get("repository") == row["sample"]["expected_repository"]
            and hit.get("source_type") == expected_type and hit.get("number") == expected_number
            for hit in row["retrieved"]
        ))

    all_citations = []
    golden_citations = []
    valid_citations = []
    citation_complete = []
    for row in rows:
        used = set((row.get("evidence") or {}).get("used_chunk_ids") or [])
        hit_by_id = {hit["chunk_id"]: hit for hit in row["retrieved"]}
        for citation in row.get("answer_citations") or []:
            all_citations.append(citation)
            valid_citations.append(citation in used)
            golden_citations.append(citation in hit_by_id and is_golden_hit(hit_by_id[citation], row["sample"]))
        if not row["sample"]["allow_refusal"] and not is_refusal(row["answer"]):
            cited_raw_ids = {hit_by_id[citation]["raw_id"] for citation in row.get("answer_citations") or [] if citation in hit_by_id}
            citation_complete.append(set(row["sample"].get("golden_document_ids") or []) <= cited_raw_ids)

    model_rows = [row for row in rows if row.get("answer_model") is not None]
    retrieval_ms = [float(row["stage_latency_ms"]["retrieval_total"]) for row in rows]
    rerank_ms = [float(row["stage_latency_ms"]["rerank"]) for row in rows if row["stage_latency_ms"].get("rerank") is not None]
    ttft_ms = [float(row["answer_model"]["ttft_ms"]) for row in model_rows if row["answer_model"].get("ttft_ms") is not None]
    answer_ms = [float(row["answer_model"]["total_ms"]) for row in model_rows]
    total_ms = [float(row["record_total_ms"]) for row in rows]
    judge_rows = [judge[(scheme, row["sample"]["id"])] for row in rows]
    rule_correct_refusal = {row["sample"]["id"]: (is_refusal(row["answer"]) == bool(row["sample"]["allow_refusal"])) for row in rows}
    judge_relevance_pass = {item["sample_id"]: item["score"]["relevance_score"] >= 0.5 for item in judge_rows}

    metrics = {
        "sample_count": len(rows),
        "answerable_count": len(answerable),
        "unanswerable_count": len(unanswerable),
        "retrieval_recall_at_1": rounded(mean(recall1)),
        "retrieval_recall_at_3": rounded(mean(recall3)),
        "retrieval_mrr": rounded(mean(reciprocal_ranks)),
        "top3_irrelevant_document_ratio": rounded(irrelevant_top3 / total_top3_slots),
        "correct_issue_pr_hit_rate": rounded(mean(tracking_hits)),
        "correct_issue_pr_denominator": len(tracking_rows),
        "answer_faithfulness": rounded(mean(item["score"]["faithfulness_score"] for item in judge_rows)),
        "answer_relevance": rounded(mean(item["score"]["relevance_score"] for item in judge_rows)),
        "citation_support_judge": rounded(mean(item["score"]["citation_support_score"] for item in judge_rows)),
        "factual_error_rate": rounded(mean(item["score"]["factual_error"] for item in judge_rows)),
        "citation_accuracy_strict_golden": rounded(mean(golden_citations)) if all_citations else 0.0,
        "citation_validity_rate": rounded(mean(valid_citations)) if all_citations else 0.0,
        "citation_completeness_strict_golden": rounded(mean(citation_complete)) if citation_complete else 0.0,
        "citation_count": len(all_citations),
        "correct_refusal_rate": rounded(mean(is_refusal(row["answer"]) for row in unanswerable)),
        "false_refusal_rate": rounded(mean(is_refusal(row["answer"]) for row in answerable)),
        "refusal_count": sum(is_refusal(row["answer"]) for row in rows),
        "retrieval_latency_ms": {"average": rounded(mean(retrieval_ms)), "p50": rounded(percentile(retrieval_ms, 50)), "p95": rounded(percentile(retrieval_ms, 95))},
        "rerank_latency_ms": {"average": rounded(mean(rerank_ms)), "p50": rounded(percentile(rerank_ms, 50)), "p95": rounded(percentile(rerank_ms, 95)), "measured_count": len(rerank_ms)},
        "time_to_first_token_ms": {"average": rounded(mean(ttft_ms)), "p50": rounded(percentile(ttft_ms, 50)), "p95": rounded(percentile(ttft_ms, 95)), "model_call_count": len(model_rows)},
        "answer_total_latency_ms": {"average": rounded(mean(answer_ms)), "p50": rounded(percentile(answer_ms, 50)), "p95": rounded(percentile(answer_ms, 95))},
        "record_total_latency_ms": {"average": rounded(mean(total_ms)), "p50": rounded(percentile(total_ms, 50)), "p95": rounded(percentile(total_ms, 95))},
        "input_tokens_total": sum(int(row["answer_model"].get("input_tokens") or 0) for row in model_rows),
        "output_tokens_total": sum(int(row["answer_model"].get("output_tokens") or 0) for row in model_rows),
        "billed_cost_usd": rounded(sum(float(row.get("billed_cost_usd") or 0.0) for row in rows)),
        "rule_judge_relevance_disagreement_rate": rounded(mean(rule_correct_refusal[item_id] != judge_relevance_pass[item_id] for item_id in rule_correct_refusal)),
    }
    return metrics


def flatten(prefix: str, value, output: dict) -> None:
    if isinstance(value, dict):
        for key, nested in value.items():
            flatten(f"{prefix}.{key}" if prefix else key, nested, output)
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        output[prefix] = value


def main() -> int:
    judge_rows = read_jsonl(JUDGE_PATH)
    failed_judges = [row for row in judge_rows if row["status"] != "success"]
    if failed_judges or len(judge_rows) != 360:
        raise RuntimeError(f"judge results incomplete: rows={len(judge_rows)} failures={len(failed_judges)}")
    judge = {(row["scheme"], row["sample_id"]): row for row in judge_rows}
    per_runs = []
    for scheme in "ABCDE":
        for repetition in (1, 2, 3):
            run_id = f"test-{scheme}-r{repetition}"
            rows = read_jsonl(RUN_ROOT / run_id / "results.jsonl")
            metrics = run_metrics(rows, judge, scheme)
            per_runs.append({"run_id": run_id, "scheme": scheme, "repetition": repetition, "metrics": metrics})

    numeric_paths: dict[str, list[float]] = {}
    summaries = {}
    for scheme in "ABCDE":
        scheme_runs = [run for run in per_runs if run["scheme"] == scheme]
        for run in scheme_runs:
            flattened = {}
            flatten("", run["metrics"], flattened)
            for path, value in flattened.items():
                numeric_paths.setdefault(f"{scheme}:{path}", []).append(float(value))
        summaries[scheme] = {
            path.split(":", 1)[1]: aggregate(values)
            for path, values in numeric_paths.items() if path.startswith(f"{scheme}:") and len(values) == 3
        }

    answerable_count = per_runs[0]["metrics"]["answerable_count"]
    unanswerable_count = per_runs[0]["metrics"]["unanswerable_count"]
    output = {
        "schema_version": 1,
        "definitions": {
            "retrieval_denominator": f"{answerable_count} answerable fixed-test questions; {unanswerable_count} allow_refusal questions excluded from Recall/MRR",
            "top3_irrelevant_document_ratio": f"strict missing-or-non-golden slots divided by 3 * {answerable_count}",
            "citation_accuracy_strict_golden": "cited chunk belongs to frozen golden document/chunk; other plausible evidence is counted non-golden",
            "citation_completeness_strict_golden": "non-refused answer cites every frozen golden document",
            "judge_mapping": "one semantic judgment per scheme/sample mapped to three semantically identical repetitions",
            "standard_deviation": "population standard deviation over three runs",
            "cost": "local models; billed API cost is 0 USD; electricity not estimated",
        },
        "judge_model": "qwen3:4b-instruct artifact 0edcdef34593 (same as answer model; fallback limitation)",
        "per_run": per_runs,
        "scheme_summary": summaries,
    }

    review_candidates = []
    for scheme in "ABCDE":
        rows = read_jsonl(RUN_ROOT / f"test-{scheme}-r1" / "results.jsonl")
        for row in rows:
            item = judge[(scheme, row["sample"]["id"])]
            mandatory = row["sample"]["difficulty"] == "hard" or bool(row["sample"]["allow_refusal"])
            stable_key = hashlib.sha256(f"judge-review-v1:{scheme}:{row['sample']['id']}".encode()).hexdigest()
            review_candidates.append((not mandatory, stable_key, scheme, row, item))
    mandatory_count = sum(not candidate[0] for candidate in review_candidates)
    review_target = max(math.ceil(len(review_candidates) * 0.20), mandatory_count)
    selected_reviews = sorted(review_candidates)[:review_target]
    output["manual_review"] = {
        "status": "pending user review",
        "reserved_count": len(selected_reviews),
        "unique_judgment_count": len(review_candidates),
        "reserved_ratio": rounded(len(selected_reviews) / len(review_candidates)),
        "selection": "all hard and allow_refusal outputs, then SHA-256 stable sample until at least 20%",
    }
    SUMMARY_ROOT.mkdir(parents=True, exist_ok=True)
    (SUMMARY_ROOT / "metrics.json").write_text(json.dumps(output, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    with (SUMMARY_ROOT / "metrics.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["scheme", "metric", "mean", "min", "max", "standard_deviation", "repetitions", "sample_count_per_run"])
        for scheme, metrics in summaries.items():
            for metric, values in sorted(metrics.items()):
                writer.writerow([scheme, metric, values["mean"], values["min"], values["max"], values["standard_deviation"], 3, 72])

    with (SUMMARY_ROOT / "judge-review-checklist.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=[
            "scheme", "sample_id", "question_type", "difficulty", "allow_refusal", "question", "answer",
            "faithfulness_score", "relevance_score", "citation_support_score", "factual_error",
            "judge_reason", "user_review_status", "user_notes",
        ])
        writer.writeheader()
        for _, _, scheme, row, item in selected_reviews:
            writer.writerow({
                "scheme": scheme, "sample_id": row["sample"]["id"], "question_type": row["sample"]["question_type"],
                "difficulty": row["sample"]["difficulty"], "allow_refusal": row["sample"]["allow_refusal"],
                "question": row["sample"]["question"], "answer": row["answer"],
                "faithfulness_score": item["score"]["faithfulness_score"],
                "relevance_score": item["score"]["relevance_score"],
                "citation_support_score": item["score"]["citation_support_score"],
                "factual_error": item["score"]["factual_error"], "judge_reason": item["score"]["reason"],
                "user_review_status": "pending", "user_notes": "",
            })
    print(json.dumps({"status": "success", "runs": len(per_runs), "schemes": list(summaries), "judge_rows": len(judge_rows)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
