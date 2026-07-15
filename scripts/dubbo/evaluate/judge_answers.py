#!/usr/bin/env python3
"""Judge the 360 unique scheme/sample outputs and preserve raw model responses."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import pathlib
import time
import urllib.error
import urllib.request


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sha256(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_jsonl(path: pathlib.Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def semantic_projection(row: dict) -> dict:
    return {key: row.get(key) for key in ("answer", "pre_constraint_answer", "answer_citations", "retrieved", "evidence")}


def supplied_evidence(row: dict, char_limit: int = 700) -> str:
    used = set((row.get("evidence") or {}).get("used_chunk_ids") or [])
    blocks = []
    for hit in row.get("retrieved") or []:
        if hit.get("chunk_id") not in used:
            continue
        blocks.append(
            f"chunk_id={hit.get('chunk_id')} raw_id={hit.get('raw_id')} repository={hit.get('repository')} "
            f"source_type={hit.get('source_type')} number={hit.get('number')} version={hit.get('version')} "
            f"state={hit.get('state')} url={hit.get('url')}\n{str(hit.get('content') or '')[:char_limit]}"
        )
    return "\n\n---\n\n".join(blocks) if blocks else "(none)"


def call_judge(config: dict, prompt: str) -> tuple[dict, float]:
    payload = {
        "model": config["model"],
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "think": config["think"],
        "format": config["format"],
        "keep_alive": "24h",
        "options": {
            "temperature": config["temperature"], "seed": config["seed"],
            "num_predict": config["max_tokens"], "num_ctx": config["context_tokens"],
        },
    }
    request = urllib.request.Request(config["endpoint"], data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=config["timeout_seconds"]) as response:
            raw = json.loads(response.read())
    except urllib.error.HTTPError as error:
        raise RuntimeError(f"HTTP {error.code}: {error.read().decode(errors='replace')[:2000]}") from error
    return raw, (time.perf_counter() - started) * 1000


def validate_score(score: dict) -> None:
    expected = {"faithfulness_score", "relevance_score", "citation_support_score", "factual_error", "reason"}
    if set(score) != expected:
        raise ValueError(f"judge keys differ: {sorted(score)}")
    for key in ("faithfulness_score", "relevance_score", "citation_support_score"):
        if score[key] not in (0.0, 0.5, 1.0):
            raise ValueError(f"invalid {key}: {score[key]}")
    if not isinstance(score["factual_error"], bool) or not isinstance(score["reason"], str):
        raise ValueError("judge boolean/reason types invalid")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default="experiments/judging/qwen3-4b-test-v1")
    parser.add_argument("--config", default="experiments/configs/judge-qwen3-4b.json")
    parser.add_argument("--prompt", default="experiments/configs/judge-prompt.txt")
    args = parser.parse_args()
    output_dir = pathlib.Path(args.output_dir)
    if output_dir.exists():
        raise RuntimeError(f"judge output already exists: {output_dir}")
    output_dir.mkdir(parents=True)
    result_path = output_dir / "results.jsonl"
    manifest_path = output_dir / "manifest.json"
    config_path = pathlib.Path(args.config)
    prompt_path = pathlib.Path(args.prompt)
    config = json.loads(config_path.read_text(encoding="utf-8"))
    template = prompt_path.read_text(encoding="utf-8")
    started_wall = utc_now()
    started = time.perf_counter()
    failures = 0
    semantic_mismatches = []

    with result_path.open("w", encoding="utf-8") as output:
        sequence = 0
        for scheme in "ABCDE":
            repetitions = [read_jsonl(pathlib.Path(f"experiments/runs/test-{scheme}-r{rep}/results.jsonl")) for rep in (1, 2, 3)]
            for index in range(72):
                sequence += 1
                base = repetitions[0][index]
                if any(semantic_projection(base) != semantic_projection(other[index]) for other in repetitions[1:]):
                    semantic_mismatches.append({"scheme": scheme, "sample_id": base["sample"]["id"]})
                    record = {"sequence": sequence, "scheme": scheme, "sample_id": base["sample"]["id"], "status": "failed", "error": "semantic outputs differ across repetitions"}
                    failures += 1
                else:
                    sample = base["sample"]
                    prompt = template
                    replacements = {
                        "{question}": sample["question"],
                        "{allow_refusal}": json.dumps(sample["allow_refusal"]),
                        "{golden_points}": json.dumps(sample["golden_points"], ensure_ascii=False),
                        "{rubric}": sample["manual_rubric"],
                        "{answer}": base["answer"],
                        "{evidence}": supplied_evidence(base),
                    }
                    for marker, value in replacements.items():
                        prompt = prompt.replace(marker, value)
                    try:
                        raw, elapsed_ms = call_judge(config, prompt)
                        content = str((raw.get("message") or {}).get("content") or "")
                        score = json.loads(content)
                        validate_score(score)
                        record = {
                            "schema_version": 1, "sequence": sequence, "scheme": scheme,
                            "sample_id": sample["id"], "question_type": sample["question_type"],
                            "difficulty": sample["difficulty"], "allow_refusal": sample["allow_refusal"],
                            "answer_sha256": hashlib.sha256(base["answer"].encode()).hexdigest(),
                            "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
                            "score": score, "judge_elapsed_ms": round(elapsed_ms, 3), "raw_response": raw,
                            "mapped_run_ids": [f"test-{scheme}-r{rep}" for rep in (1, 2, 3)],
                            "status": "success", "error": None,
                        }
                    except Exception as error:
                        failures += 1
                        record = {
                            "schema_version": 1, "sequence": sequence, "scheme": scheme,
                            "sample_id": sample["id"], "status": "failed",
                            "error": f"{type(error).__name__}: {error}",
                        }
                output.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
                output.flush()
                print(json.dumps({"completed": sequence, "total": 360, "scheme": scheme, "status": record["status"]}))

    manifest = {
        "schema_version": 1, "status": "success" if not failures else "completed_with_failures",
        "started_at": started_wall, "completed_at": utc_now(), "elapsed_ms": round((time.perf_counter() - started) * 1000, 3),
        "judge_config": config, "judge_config_sha256": sha256(config_path), "judge_prompt_sha256": sha256(prompt_path),
        "unique_judgment_count": 360, "mapped_experiment_result_count": 1080,
        "failure_count": failures, "semantic_mismatches": semantic_mismatches,
        "results": str(result_path), "results_sha256": sha256(result_path), "results_bytes": result_path.stat().st_size,
        "billed_cost_usd": 0.0, "cost_note": "local Ollama; electricity not estimated",
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, sort_keys=True))
    return 0 if not failures else 2


if __name__ == "__main__":
    raise SystemExit(main())
