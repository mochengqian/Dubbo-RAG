#!/usr/bin/env python3
"""Import a deterministic, bounded corpus slice through Ragent's real HTTP APIs."""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import mimetypes
import os
import pathlib
import sys
import urllib.error
import urllib.request
import uuid
from typing import Any


METADATA_FIELDS = (
    "chunk_id", "raw_id", "source_type", "repository", "number", "version", "title", "url",
    "collected_at", "state", "release_tag", "config_keys", "class_names", "exception_names",
    "closing_issue_numbers", "referenced_numbers", "related_release_tags", "upstream_commit_or_version",
)


def read_jsonl(path: pathlib.Path) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def sha256(path: pathlib.Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def request_json(url: str, method: str = "GET", payload: object | None = None, token: str | None = None, body: bytes | None = None, content_type: str = "application/json") -> dict[str, Any]:
    headers = {"User-Agent": "dubbo-rag-corpus-importer/1", "Content-Type": content_type}
    if token:
        headers["Authorization"] = token
    data = body if body is not None else (json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None)
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {error.code} {method} {url}: {detail[:1000]}") from error


def multipart(fields: dict[str, str], file_field: str, file_path: pathlib.Path) -> tuple[bytes, str]:
    boundary = "----dubbo-rag-" + uuid.uuid4().hex
    lines: list[bytes] = []
    for name, value in fields.items():
        lines.extend([
            f"--{boundary}\r\n".encode(),
            f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode(),
            value.encode("utf-8"), b"\r\n",
        ])
    mime = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
    lines.extend([
        f"--{boundary}\r\n".encode(),
        f'Content-Disposition: form-data; name="{file_field}"; filename="{file_path.name}"\r\n'.encode(),
        f"Content-Type: {mime}\r\n\r\n".encode(),
        file_path.read_bytes(), b"\r\n", f"--{boundary}--\r\n".encode(),
    ])
    return b"".join(lines), f"multipart/form-data; boundary={boundary}"


def stratified(records: list[dict[str, Any]], limit: int) -> list[dict[str, Any]]:
    groups: dict[tuple[str, str], collections.deque[dict[str, Any]]] = {}
    for record in sorted(records, key=lambda item: str(item["chunk_id"])):
        key = (str(record.get("repository")), str(record.get("source_type")))
        groups.setdefault(key, collections.deque()).append(record)
    selected = []
    keys = sorted(groups)
    while len(selected) < limit and keys:
        remaining = []
        for key in keys:
            queue = groups[key]
            if queue and len(selected) < limit:
                selected.append(queue.popleft())
            if queue:
                remaining.append(key)
        keys = remaining
    return selected


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="datasets/processed/chunks.jsonl")
    parser.add_argument("--output", default="datasets/manifests/ragent-import.json")
    parser.add_argument("--base-url", default=os.getenv("RAG_BASE_URL", "http://127.0.0.1:9090/api/ragent"))
    parser.add_argument("--limit", type=int, default=100)
    args = parser.parse_args()
    if args.limit <= 0:
        parser.error("limit must be positive")
    username = os.getenv("RAG_SMOKE_USERNAME", "admin")
    password = os.getenv("RAG_SMOKE_PASSWORD", "admin")
    input_path = pathlib.Path(args.input)
    output_path = pathlib.Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    records = read_jsonl(input_path)
    selected = stratified(records, min(args.limit, len(records)))
    dataset_sha = sha256(input_path)
    collection = f"dubbo_corpus_{dataset_sha[:12]}_meta_v1"
    manifest: dict[str, Any] = {
        "schema_version": 2,
        "input": str(input_path),
        "input_sha256": dataset_sha,
        "total_available_chunks": len(records),
        "requested_limit": args.limit,
        "selected_chunks": len(selected),
        "selection": "deterministic round-robin by repository and source_type, then chunk_id",
        "is_full_import": len(selected) == len(records),
        "truncation_reason": None if len(selected) == len(records) else "bounded phase-3 API import smoke; full corpus remains frozen for experiment indexing",
        "collection": collection,
        "metadata_fields": list(METADATA_FIELDS),
        "status": "running",
        "mappings": [],
    }
    output_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    try:
        login = request_json(f"{args.base_url}/auth/login", "POST", {"username": username, "password": password})
        token = str(login["data"]["token"])
        kb = request_json(f"{args.base_url}/knowledge-base", "POST", {
            "name": f"Dubbo Corpus {dataset_sha[:12]}",
            "embeddingModel": "qwen3-embedding-local-0.6b",
            "collectionName": collection,
        }, token)
        kb_id = str(kb["data"])
        provenance = pathlib.Path("work/import/dubbo-corpus-provenance.md")
        provenance.parent.mkdir(parents=True, exist_ok=True)
        provenance.write_text(
            f"# Dubbo corpus import provenance\n\nDataset SHA-256: `{dataset_sha}`\n\n"
            f"This HTTP import contains {len(selected)} deterministic smoke chunks out of {len(records)} frozen chunks.\n",
            encoding="utf-8",
        )
        body, content_type = multipart({
            "sourceType": "file", "processMode": "chunk", "chunkStrategy": "fixed_size",
            "chunkConfig": '{"chunkSize":1200,"overlapSize":150}',
        }, "file", provenance)
        document = request_json(f"{args.base_url}/knowledge-base/{kb_id}/docs/upload", "POST", token=token, body=body, content_type=content_type)
        document_id = str(document["data"]["id"])
        mappings = []
        for index, chunk in enumerate(selected):
            metadata = {field: chunk.get(field) for field in METADATA_FIELDS}
            response = request_json(f"{args.base_url}/knowledge-base/docs/{document_id}/chunks", "POST", {
                "content": chunk["content"], "index": index, "metadata": metadata,
            }, token)
            mappings.append({
                "corpus_chunk_id": chunk["chunk_id"],
                "raw_id": chunk["raw_id"],
                "url": chunk["url"],
                "ragent_chunk_id": str(response["data"]["id"]),
            })
            if (index + 1) % 25 == 0:
                print(json.dumps({"imported": index + 1, "selected": len(selected)}, ensure_ascii=False))
        manifest.update({"status": "success", "knowledge_base_id": kb_id, "document_id": document_id, "mappings": mappings})
    except Exception as error:
        manifest.update({"status": "failed", "error": f"{type(error).__name__}: {error}"})
        output_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        raise
    output_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": manifest["status"], "knowledge_base_id": manifest["knowledge_base_id"],
        "document_id": manifest["document_id"], "imported_chunks": len(manifest["mappings"]),
        "collection": collection, "manifest": str(output_path),
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
