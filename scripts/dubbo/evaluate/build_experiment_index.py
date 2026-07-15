#!/usr/bin/env python3
"""Build a full-corpus normalized embedding index with Ollama's OpenAI-compatible API."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import pathlib
import time
import urllib.request

import numpy as np


def sha256(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_jsonl(path: pathlib.Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def embed(endpoint: str, model: str, texts: list[str], dimensions: int, timeout: int) -> tuple[np.ndarray, dict]:
    payload = json.dumps({"model": model, "input": texts, "dimensions": dimensions}).encode()
    request = urllib.request.Request(endpoint, data=payload, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        result = json.load(response)
    ordered = sorted(result["data"], key=lambda row: row["index"])
    vectors = np.asarray([row["embedding"] for row in ordered], dtype=np.float32)
    return vectors, result.get("usage") or {}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="datasets/processed/chunks.jsonl")
    parser.add_argument("--output", default="experiments/index/qwen3-embedding-0.6b-1024.npz")
    parser.add_argument("--manifest", default="experiments/index/manifest.json")
    parser.add_argument("--endpoint", default="http://127.0.0.1:11434/v1/embeddings")
    parser.add_argument("--model", default="qwen3-embedding:0.6b")
    parser.add_argument("--artifact", default="ac6da0dfba84")
    parser.add_argument("--dimensions", type=int, default=1024)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--timeout", type=int, default=180)
    args = parser.parse_args()

    input_path = pathlib.Path(args.input)
    output_path = pathlib.Path(args.output)
    manifest_path = pathlib.Path(args.manifest)
    rows = read_jsonl(input_path)
    started = time.perf_counter()
    batches: list[np.ndarray] = []
    usage_tokens = 0
    for start in range(0, len(rows), args.batch_size):
        batch = rows[start:start + args.batch_size]
        vectors, usage = embed(args.endpoint, args.model, [row["content"] for row in batch], args.dimensions, args.timeout)
        if vectors.shape != (len(batch), args.dimensions):
            raise RuntimeError(f"unexpected embedding shape at {start}: {vectors.shape}")
        batches.append(vectors)
        usage_tokens += int(usage.get("total_tokens") or 0)
        if start == 0 or (start + len(batch)) % 256 == 0 or start + len(batch) == len(rows):
            print(json.dumps({"embedded": start + len(batch), "total": len(rows), "usage_tokens": usage_tokens}))
    matrix = np.concatenate(batches, axis=0)
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    if np.any(norms == 0):
        raise RuntimeError("embedding index contains zero-norm rows")
    matrix = matrix / norms
    output_path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(output_path, embeddings=matrix.astype(np.float32))
    manifest = {
        "schema_version": 1,
        "created_at": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "corpus": str(input_path),
        "corpus_sha256": sha256(input_path),
        "chunk_count": len(rows),
        "chunk_order": "exact JSONL row order",
        "provider": "ollama-openai-compatible",
        "endpoint": args.endpoint,
        "model": args.model,
        "artifact": args.artifact,
        "dimensions": args.dimensions,
        "batch_size": args.batch_size,
        "normalized": True,
        "usage_tokens": usage_tokens,
        "elapsed_ms": round((time.perf_counter() - started) * 1000, 3),
        "index": str(output_path),
        "index_sha256": sha256(output_path),
        "index_bytes": output_path.stat().st_size,
    }
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
