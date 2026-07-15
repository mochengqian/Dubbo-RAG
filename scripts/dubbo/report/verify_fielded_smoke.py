#!/usr/bin/env python3
"""Verify that an exact issue query ranks a chunk carrying the matching public source metadata first."""

from __future__ import annotations

import argparse
import json
import pathlib


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", default="datasets/manifests/ragent-import-metadata-v1.json")
    parser.add_argument("--smoke", default="evidence/logs/fielded-retrieval-smoke-after-order-fix.json")
    parser.add_argument("--raw-id", default="github:apache/dubbo-admin:issue:1178")
    parser.add_argument("--output", default="evidence/logs/fielded-retrieval-verification.json")
    args = parser.parse_args()

    manifest = json.loads(pathlib.Path(args.manifest).read_text(encoding="utf-8"))
    smoke = json.loads(pathlib.Path(args.smoke).read_text(encoding="utf-8"))
    expected = [item["ragent_chunk_id"] for item in manifest["mappings"] if item["raw_id"] == args.raw_id]
    retrieved = smoke["response"]["data"]["retrievedChunkIds"]
    record = {
        "raw_id": args.raw_id,
        "expected_ragent_chunk_ids": expected,
        "first_retrieved_chunk_id": retrieved[0] if retrieved else None,
        "expected_in_results": any(item in retrieved for item in expected),
        "first_is_expected": bool(retrieved and retrieved[0] in expected),
        "retrieved_count": len(retrieved),
        "latency_ms": smoke["response"]["data"]["latencyMs"],
        "status": "success" if retrieved and retrieved[0] in expected else "failed",
    }
    output = pathlib.Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(record, ensure_ascii=False))
    return 0 if record["status"] == "success" else 1


if __name__ == "__main__":
    raise SystemExit(main())
