#!/usr/bin/env python3
"""Create a traceable 360-row judgment view from v1 plus successful retries."""

from __future__ import annotations

import hashlib
import json
import pathlib


def read_jsonl(path: pathlib.Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    source_dir = pathlib.Path("experiments/judging/qwen3-4b-test-v1")
    retry_dir = pathlib.Path("experiments/judging/qwen3-4b-test-v1-retry1")
    output_dir = pathlib.Path("experiments/judging/qwen3-4b-test-v1-merged")
    if output_dir.exists():
        raise RuntimeError(f"merged output already exists: {output_dir}")
    source = read_jsonl(source_dir / "results.jsonl")
    retries = {(row["scheme"], row["sample_id"]): row for row in read_jsonl(retry_dir / "results.jsonl")}
    output_dir.mkdir(parents=True)
    output_path = output_dir / "results.jsonl"
    failures = 0
    with output_path.open("w", encoding="utf-8") as output:
        for row in source:
            if row["status"] == "success":
                merged = dict(row)
                merged["judgment_source"] = "qwen3-4b-test-v1"
            else:
                retry = retries.get((row["scheme"], row["sample_id"]))
                if not retry or retry["status"] != "success":
                    failures += 1
                    merged = dict(row)
                    merged["judgment_source"] = "unresolved"
                else:
                    merged = dict(retry)
                    merged["judgment_source"] = "qwen3-4b-test-v1-retry1"
                    merged["original_failure"] = row["error"]
            output.write(json.dumps(merged, ensure_ascii=False, sort_keys=True) + "\n")
    manifest = {
        "schema_version": 1, "status": "success" if not failures and len(source) == 360 else "invalid",
        "row_count": len(source), "unresolved_failure_count": failures,
        "source_results_sha256": sha256(source_dir / "results.jsonl"),
        "retry_results_sha256": sha256(retry_dir / "results.jsonl"),
        "results": str(output_path), "results_sha256": sha256(output_path), "results_bytes": output_path.stat().st_size,
    }
    (output_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(manifest, sort_keys=True))
    return 0 if manifest["status"] == "success" else 1


if __name__ == "__main__":
    raise SystemExit(main())
