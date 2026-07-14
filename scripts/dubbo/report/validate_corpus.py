#!/usr/bin/env python3
"""Fail fast when generated corpus artifacts violate required invariants."""

from __future__ import annotations

import hashlib
import json
import pathlib
import sys


RAW_REQUIRED = {
    "raw_id", "source_type", "repository", "source_id", "number", "title", "body", "comments", "state",
    "labels", "author", "created_at", "updated_at", "closed_at", "merged_at", "milestone", "release_tag",
    "url", "collected_at", "upstream_commit_or_version",
}
CHUNK_REQUIRED = {
    "chunk_id", "raw_id", "source_type", "repository", "number", "version", "title", "url", "collected_at",
    "content", "content_sha256", "upstream_commit_or_version",
}


def rows(path: pathlib.Path):
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            if line.strip():
                yield line_number, json.loads(line)


def validate_required(path: pathlib.Path, required: set[str]) -> tuple[int, set[str]]:
    count = 0
    identifiers: set[str] = set()
    id_field = "chunk_id" if "chunk_id" in required else "raw_id"
    for line_number, row in rows(path):
        count += 1
        missing = sorted(required - set(row))
        if missing:
            raise AssertionError(f"{path}:{line_number} missing keys: {missing}")
        identifier = str(row[id_field])
        if identifier in identifiers:
            raise AssertionError(f"{path}:{line_number} duplicate {id_field}: {identifier}")
        identifiers.add(identifier)
        if id_field == "chunk_id":
            actual = hashlib.sha256(str(row["content"]).encode("utf-8")).hexdigest()
            if actual != row["content_sha256"]:
                raise AssertionError(f"{path}:{line_number} content hash mismatch")
    return count, identifiers


def main() -> int:
    raw_paths = [pathlib.Path("datasets/raw/git-documents.jsonl"), pathlib.Path("datasets/raw/github-records.jsonl")]
    raw_count = 0
    raw_ids: set[str] = set()
    for path in raw_paths:
        count, identifiers = validate_required(path, RAW_REQUIRED)
        if raw_ids & identifiers:
            raise AssertionError(f"raw_id collision across inputs: {sorted(raw_ids & identifiers)[:3]}")
        raw_ids.update(identifiers)
        raw_count += count
    document_count, document_ids = validate_required(pathlib.Path("datasets/processed/documents.jsonl"), RAW_REQUIRED)
    chunk_count, _ = validate_required(pathlib.Path("datasets/processed/chunks.jsonl"), CHUNK_REQUIRED)
    if not document_ids.issubset(raw_ids):
        raise AssertionError("processed document contains raw_id absent from raw inputs")
    for line_number, chunk in rows(pathlib.Path("datasets/processed/chunks.jsonl")):
        if chunk["raw_id"] not in document_ids:
            raise AssertionError(f"chunk line {line_number} points to unknown raw_id {chunk['raw_id']}")
        if int(chunk.get("char_count") or 0) > 1200:
            raise AssertionError(f"chunk line {line_number} exceeds 1200 characters")
    print(json.dumps({
        "status": "valid",
        "raw_records": raw_count,
        "processed_documents": document_count,
        "chunks": chunk_count,
        "checks": ["required_fields", "unique_ids", "referential_integrity", "content_sha256", "max_chunk_length"],
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
