#!/usr/bin/env python3
"""Fail if A-E do not share every required experimental control."""

from __future__ import annotations

import json
import pathlib


CONTROLLED_FIELDS = (
    "corpus", "evaluation", "index", "prompt", "top_k", "vector_candidate_limit",
    "keyword_candidate_limit", "rerank_candidate_limit", "rerank_chunk_chars",
    "prompt_chunk_chars", "prompt_evidence_limit", "rrf_k", "concurrency",
    "timeout_seconds", "answer", "embedding", "rerank", "query_rewrite_enabled",
)


def main() -> int:
    paths = sorted(pathlib.Path("experiments/configs").glob("[A-E]-*.json"))
    if len(paths) != 5:
        raise RuntimeError(f"expected exactly five A-E configs, found {len(paths)}")
    configs = [json.loads(path.read_text(encoding="utf-8")) for path in paths]
    if [config["scheme"] for config in configs] != list("ABCDE"):
        raise RuntimeError("configs must sort into schemes A, B, C, D and E")
    baseline = {field: configs[0][field] for field in CONTROLLED_FIELDS}
    for path, config in zip(paths[1:], configs[1:]):
        differences = [field for field in CONTROLLED_FIELDS if config[field] != baseline[field]]
        if differences:
            raise RuntimeError(f"controlled fields differ in {path}: {differences}")
    expected_switches = {
        "A": (True, False, False, False, False, False, False),
        "B": (False, True, False, False, False, False, False),
        "C": (True, True, True, True, False, False, False),
        "D": (True, True, True, True, True, False, False),
        "E": (True, True, True, True, True, True, True),
    }
    fields = ("vector_enabled", "keyword_enabled", "fusion_enabled", "fielded_retrieval_enabled", "rerank_enabled", "citation_constraint_enabled", "evidence_gate_enabled")
    for path, config in zip(paths, configs):
        actual = tuple(bool(config[field]) for field in fields)
        if actual != expected_switches[config["scheme"]]:
            raise RuntimeError(f"unexpected switches in {path}: {actual}")
    print(json.dumps({"status": "valid", "schemes": list("ABCDE"), "controlled_fields": list(CONTROLLED_FIELDS)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
