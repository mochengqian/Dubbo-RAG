#!/usr/bin/env python3
"""Validate all 15 canonical A-E test runs and emit a machine-readable report."""

from __future__ import annotations

import hashlib
import json
import pathlib


ROOT = pathlib.Path("experiments/runs")
OUTPUT = pathlib.Path("experiments/summaries/run-validation.json")
REQUIRED_CHUNK_FIELDS = ("chunk_id", "raw_id", "source_type", "repository", "title", "url", "collected_at", "rank", "content")


def sha256(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_jsonl(path: pathlib.Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> int:
    expected_ids = [row["id"] for row in read_jsonl(pathlib.Path("datasets/evaluation/v3/frozen/test.jsonl"))]
    errors: list[str] = []
    run_reports = []
    reference_controls = None
    control_keys = ("corpus_sha256", "evaluation_sha256", "index_sha256", "prompt_sha256", "git_sha", "platform", "concurrency")
    config_control_keys = ("answer", "embedding", "rerank", "prompt", "top_k", "vector_candidate_limit", "keyword_candidate_limit", "rerank_candidate_limit", "rerank_chunk_chars", "prompt_chunk_chars", "prompt_evidence_limit", "rrf_k", "concurrency", "timeout_seconds", "query_rewrite_enabled")

    for scheme in "ABCDE":
        for repetition in range(1, 4):
            run_id = f"test-{scheme}-r{repetition}"
            run_dir = ROOT / run_id
            manifest_path = run_dir / "manifest.json"
            result_path = run_dir / "results.jsonl"
            if not manifest_path.exists() or not result_path.exists():
                errors.append(f"{run_id}: missing manifest or results")
                continue
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            rows = read_jsonl(result_path)
            actual_ids = [row.get("sample", {}).get("id") for row in rows]
            if manifest.get("status") != "success" or manifest.get("success_count") != 72 or manifest.get("failure_count") != 0:
                errors.append(f"{run_id}: unsuccessful manifest counts")
            if len(rows) != 72 or actual_ids != expected_ids:
                errors.append(f"{run_id}: sample count/order mismatch")
            actual_hash = sha256(result_path)
            if actual_hash != manifest.get("results_sha256"):
                errors.append(f"{run_id}: results hash mismatch")
            controls = {key: manifest.get(key) for key in control_keys}
            controls["config"] = {key: manifest["config"].get(key) for key in config_control_keys}
            if reference_controls is None:
                reference_controls = controls
            elif controls != reference_controls:
                errors.append(f"{run_id}: controlled environment/model fields differ")
            for row in rows:
                sample_id = row.get("sample", {}).get("id", "unknown")
                if row.get("status") != "success" or row.get("error") is not None:
                    errors.append(f"{run_id}/{sample_id}: failed row")
                    continue
                required_row_fields = ("retrieved", "stage_latency_ms", "evidence", "answer", "answer_prompt_sha256", "record_total_ms")
                if any(field not in row for field in required_row_fields):
                    errors.append(f"{run_id}/{sample_id}: missing result field")
                for hit in row.get("retrieved", []):
                    missing = [field for field in REQUIRED_CHUNK_FIELDS if hit.get(field) in (None, "")]
                    if missing:
                        errors.append(f"{run_id}/{sample_id}: hit missing {missing}")
                answer_model = row.get("answer_model")
                if answer_model is not None and any(key not in answer_model for key in ("ttft_ms", "total_ms", "input_tokens", "output_tokens", "raw_final_event")):
                    errors.append(f"{run_id}/{sample_id}: incomplete answer model trace")
                if scheme in "DE" and row.get("retrieved") and row.get("stage_latency_ms", {}).get("rerank") is None:
                    errors.append(f"{run_id}/{sample_id}: missing rerank timing")
                if scheme == "E":
                    evidence = row.get("evidence") or {}
                    if any(key not in evidence for key in ("used_chunk_ids", "citation_urls", "refusal_reason", "retrieval_trace", "citation_constraint_passed")):
                        errors.append(f"{run_id}/{sample_id}: incomplete E evidence trace")
            run_reports.append({
                "run_id": run_id,
                "scheme": scheme,
                "repetition": repetition,
                "status": manifest.get("status"),
                "sample_count": len(rows),
                "elapsed_ms": manifest.get("elapsed_ms"),
                "results_sha256": actual_hash,
                "results_bytes": result_path.stat().st_size,
            })

    report = {
        "schema_version": 1,
        "status": "valid" if not errors else "invalid",
        "expected_run_count": 15,
        "validated_run_count": len(run_reports),
        "expected_samples_per_run": 72,
        "validated_result_rows": sum(run["sample_count"] for run in run_reports),
        "errors": errors,
        "controlled_values": reference_controls,
        "runs": run_reports,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({key: report[key] for key in ("status", "validated_run_count", "validated_result_rows", "errors")}, ensure_ascii=False, sort_keys=True))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
