#!/usr/bin/env python3
"""Create deterministic section-aware chunks while preserving citation metadata."""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import sys
from typing import Any


def read_jsonl(path: pathlib.Path) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def assemble(record: dict[str, Any]) -> str:
    parts = []
    if record.get("title"):
        parts.append(f"# {record['title']}")
    if record.get("body"):
        parts.append(str(record["body"]))
    for comment in record.get("comments") or []:
        author = comment.get("author") or "unknown"
        association = comment.get("author_association") or "NONE"
        parts.append(f"## Comment by {author} ({association})\n{comment.get('body') or ''}")
    return "\n\n".join(parts).strip()


def split_text(text: str, max_chars: int, overlap: int) -> list[str]:
    paragraphs = [item.strip() for item in re.split(r"\n\s*\n", text) if item.strip()]
    chunks: list[str] = []
    current = ""
    for paragraph in paragraphs:
        pieces = [paragraph[i:i + max_chars] for i in range(0, len(paragraph), max_chars)] if len(paragraph) > max_chars else [paragraph]
        for piece in pieces:
            candidate = f"{current}\n\n{piece}".strip() if current else piece
            if len(candidate) <= max_chars:
                current = candidate
                continue
            if current:
                chunks.append(current)
                prefix = current[-overlap:] if overlap else ""
                current = f"{prefix}\n\n{piece}".strip()
                if len(current) > max_chars:
                    chunks.append(current[:max_chars])
                    current = current[max_chars - overlap:] if overlap else current[max_chars:]
            else:
                chunks.append(piece[:max_chars])
                current = piece[max_chars - overlap:] if overlap else piece[max_chars:]
    if current:
        chunks.append(current)
    return [item for item in chunks if item.strip()]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="datasets/processed/documents.jsonl")
    parser.add_argument("--output", default="datasets/processed/chunks.jsonl")
    parser.add_argument("--manifest", default="datasets/manifests/chunking.json")
    parser.add_argument("--max-chars", type=int, default=1200)
    parser.add_argument("--overlap", type=int, default=150)
    args = parser.parse_args()
    if args.max_chars <= 0 or args.overlap < 0 or args.overlap >= args.max_chars:
        parser.error("require max-chars > overlap >= 0")

    input_path = pathlib.Path(args.input)
    output_path = pathlib.Path(args.output)
    manifest_path = pathlib.Path(args.manifest)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    records = read_jsonl(input_path)
    chunks = []
    for record in records:
        text = assemble(record)
        for index, content in enumerate(split_text(text, args.max_chars, args.overlap)):
            identity = f"{record['raw_id']}:{index}:{content}".encode("utf-8")
            chunk_id = "dubbo-" + hashlib.sha256(identity).hexdigest()[:24]
            chunks.append({
                "chunk_id": chunk_id,
                "raw_id": record["raw_id"],
                "chunk_index": index,
                "content": content,
                "content_sha256": hashlib.sha256(content.encode("utf-8")).hexdigest(),
                "char_count": len(content),
                "source_type": record.get("source_type"),
                "repository": record.get("repository"),
                "number": record.get("number"),
                "version": record.get("normalized_versions") or [],
                "title": record.get("title"),
                "url": record.get("url"),
                "collected_at": record.get("collected_at"),
                "upstream_commit_or_version": record.get("upstream_commit_or_version"),
                "state": record.get("state"),
                "release_tag": record.get("release_tag"),
                "config_keys": record.get("config_keys") or [],
                "class_names": record.get("class_names") or [],
                "exception_names": record.get("exception_names") or [],
                "referenced_numbers": record.get("referenced_numbers") or [],
                "closing_issue_numbers": record.get("closing_issue_numbers") or [],
                "related_release_tags": record.get("related_release_tags") or [],
            })
    with output_path.open("w", encoding="utf-8") as handle:
        for chunk in chunks:
            handle.write(json.dumps(chunk, ensure_ascii=False, sort_keys=True) + "\n")
    manifest = {
        "schema_version": 1,
        "input": str(input_path),
        "output": str(output_path),
        "documents": len(records),
        "chunks": len(chunks),
        "max_chars": args.max_chars,
        "overlap_chars": args.overlap,
        "strategy": "blank-line/section aware packing with deterministic character fallback",
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
