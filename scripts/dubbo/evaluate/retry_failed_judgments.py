#!/usr/bin/env python3
"""Retry only failed v1 judgments with a larger JSON output budget; never overwrite v1."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import pathlib
import time


MODULE_PATH = pathlib.Path(__file__).with_name("judge_answers.py")
SPEC = importlib.util.spec_from_file_location("judge_answers", MODULE_PATH)
JUDGE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(JUDGE)


def main() -> int:
    source_dir = pathlib.Path("experiments/judging/qwen3-4b-test-v1")
    output_dir = pathlib.Path("experiments/judging/qwen3-4b-test-v1-retry1")
    if output_dir.exists():
        raise RuntimeError(f"retry output already exists: {output_dir}")
    source_manifest = json.loads((source_dir / "manifest.json").read_text(encoding="utf-8"))
    source_rows = JUDGE.read_jsonl(source_dir / "results.jsonl")
    failed = [row for row in source_rows if row["status"] != "success"]
    if not failed or source_manifest["status"] == "success":
        raise RuntimeError("source has no failed judgments to retry")
    output_dir.mkdir(parents=True)
    config = json.loads(pathlib.Path("experiments/configs/judge-qwen3-4b.json").read_text(encoding="utf-8"))
    config["max_tokens"] = 384
    template = pathlib.Path("experiments/configs/judge-prompt.txt").read_text(encoding="utf-8")
    result_path = output_dir / "results.jsonl"
    retry_failures = 0
    started = time.perf_counter()
    with result_path.open("w", encoding="utf-8") as output:
        for retry_sequence, failure in enumerate(failed, start=1):
            scheme, sample_id = failure["scheme"], failure["sample_id"]
            row = next(row for row in JUDGE.read_jsonl(pathlib.Path(f"experiments/runs/test-{scheme}-r1/results.jsonl")) if row["sample"]["id"] == sample_id)
            sample = row["sample"]
            prompt = template
            replacements = {
                "{question}": sample["question"], "{allow_refusal}": json.dumps(sample["allow_refusal"]),
                "{golden_points}": json.dumps(sample["golden_points"], ensure_ascii=False), "{rubric}": sample["manual_rubric"],
                "{answer}": row["answer"], "{evidence}": JUDGE.supplied_evidence(row),
            }
            for marker, value in replacements.items():
                prompt = prompt.replace(marker, value)
            raw = None
            try:
                raw, elapsed_ms = JUDGE.call_judge(config, prompt)
                content = str((raw.get("message") or {}).get("content") or "")
                score = json.loads(content)
                JUDGE.validate_score(score)
                record = {
                    "schema_version": 1, "sequence": failure["sequence"], "retry_sequence": retry_sequence,
                    "retry_of_error": failure["error"], "scheme": scheme, "sample_id": sample_id,
                    "question_type": sample["question_type"], "difficulty": sample["difficulty"], "allow_refusal": sample["allow_refusal"],
                    "answer_sha256": hashlib.sha256(row["answer"].encode()).hexdigest(),
                    "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(), "score": score,
                    "judge_elapsed_ms": round(elapsed_ms, 3), "raw_response": raw,
                    "mapped_run_ids": [f"test-{scheme}-r{rep}" for rep in (1, 2, 3)], "status": "success", "error": None,
                }
            except Exception as error:
                retry_failures += 1
                record = {
                    "schema_version": 1, "sequence": failure["sequence"], "retry_sequence": retry_sequence,
                    "scheme": scheme, "sample_id": sample_id, "status": "failed",
                    "error": f"{type(error).__name__}: {error}", "raw_response": raw,
                }
            output.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
            output.flush()
            print(json.dumps({"completed": retry_sequence, "total": len(failed), "status": record["status"]}))
    manifest = {
        "schema_version": 1, "status": "success" if not retry_failures else "completed_with_failures",
        "source_manifest_sha256": JUDGE.sha256(source_dir / "manifest.json"),
        "source_results_sha256": JUDGE.sha256(source_dir / "results.jsonl"),
        "retry_config": config, "retry_count": len(failed), "failure_count": retry_failures,
        "elapsed_ms": round((time.perf_counter() - started) * 1000, 3),
        "results": str(result_path), "results_sha256": JUDGE.sha256(result_path), "results_bytes": result_path.stat().st_size,
    }
    (output_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, sort_keys=True))
    return 0 if not retry_failures else 2


if __name__ == "__main__":
    raise SystemExit(main())
