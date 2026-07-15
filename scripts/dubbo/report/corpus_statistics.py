#!/usr/bin/env python3
"""Compute corpus statistics only from generated machine-readable artifacts."""

from __future__ import annotations

import argparse
import collections
import csv
import json
import math
import pathlib
import statistics
import sys
from typing import Any


REQUIRED_RAW_FIELDS = [
    "source_type", "repository", "source_id", "number", "title", "body", "comments", "state", "labels",
    "author", "created_at", "updated_at", "closed_at", "merged_at", "milestone", "release_tag", "url",
    "collected_at", "upstream_commit_or_version",
]


def read_jsonl(path: pathlib.Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def distribution(values: list[int]) -> dict[str, float | int | None]:
    if not values:
        return {"count": 0, "min": None, "p50": None, "p95": None, "max": None, "mean": None}
    ordered = sorted(values)
    index95 = min(len(ordered) - 1, max(0, math.ceil(len(ordered) * 0.95) - 1))
    return {
        "count": len(values),
        "min": ordered[0],
        "p50": statistics.median(ordered),
        "p95": ordered[index95],
        "max": ordered[-1],
        "mean": statistics.fmean(ordered),
    }


def counter_dict(records: list[dict[str, Any]], field: str) -> dict[str, int]:
    return dict(sorted(collections.Counter(str(item.get(field) or "missing") for item in records).items()))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", nargs="+", default=["datasets/raw/git-documents.jsonl", "datasets/raw/github-records.jsonl"])
    parser.add_argument("--documents", default="datasets/processed/documents.jsonl")
    parser.add_argument("--chunks", default="datasets/processed/chunks.jsonl")
    parser.add_argument("--cleaning-report", default="datasets/statistics/cleaning-report.json")
    parser.add_argument("--json-output", default="datasets/statistics/corpus-statistics.json")
    parser.add_argument("--csv-output", default="datasets/statistics/corpus-counts.csv")
    parser.add_argument("--missing-output", default="datasets/statistics/missing-fields.csv")
    args = parser.parse_args()
    raw = []
    raw_inputs = {}
    for value in args.raw:
        records = read_jsonl(pathlib.Path(value))
        raw_inputs[value] = len(records)
        raw.extend(records)
    documents = read_jsonl(pathlib.Path(args.documents))
    chunks = read_jsonl(pathlib.Path(args.chunks))
    cleaning_report = json.loads(pathlib.Path(args.cleaning_report).read_text(encoding="utf-8"))

    missing = []
    for field in REQUIRED_RAW_FIELDS:
        count = sum(1 for item in raw if item.get(field) in (None, "", [], {}))
        missing.append({"field": field, "missing_count": count, "record_count": len(raw), "missing_ratio": count / len(raw) if raw else 0.0})

    state_by_source: dict[str, dict[str, int]] = {}
    for source_type in ("issue", "pull_request", "release"):
        state_by_source[source_type] = counter_dict([item for item in documents if item.get("source_type") == source_type], "state")
    stats = {
        "schema_version": 1,
        "raw_inputs": raw_inputs,
        "raw_records": len(raw),
        "cleaned_records": len(documents),
        "filtered_records": cleaning_report.get("filtered_records", 0),
        "filter_reason_counts": cleaning_report.get("reason_counts", {}),
        "chunks": len(chunks),
        "document_length_chars": distribution([len(str(item.get("body") or "")) for item in documents]),
        "chunk_length_chars": distribution([int(item.get("char_count") or 0) for item in chunks]),
        "source_type_counts_raw": counter_dict(raw, "source_type"),
        "source_type_counts_cleaned": counter_dict(documents, "source_type"),
        "source_type_counts_chunks": counter_dict(chunks, "source_type"),
        "repository_counts_raw": counter_dict(raw, "repository"),
        "repository_counts_cleaned": counter_dict(documents, "repository"),
        "repository_counts_chunks": counter_dict(chunks, "repository"),
        "state_distributions": state_by_source,
        "release_count": sum(1 for item in documents if item.get("source_type") == "release"),
        "missing_fields": missing,
    }
    json_output = pathlib.Path(args.json_output)
    csv_output = pathlib.Path(args.csv_output)
    missing_output = pathlib.Path(args.missing_output)
    for path in (json_output, csv_output, missing_output):
        path.parent.mkdir(parents=True, exist_ok=True)
    json_output.write_text(json.dumps(stats, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    with csv_output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["dimension", "value", "raw_count", "cleaned_count", "chunk_count"])
        values = sorted(set(stats["repository_counts_raw"]) | set(stats["source_type_counts_raw"]))
        for value in values:
            dimension = "repository" if value.startswith("apache/") else "source_type"
            writer.writerow([
                dimension, value,
                stats[f"{dimension}_counts_raw"].get(value, 0),
                stats[f"{dimension}_counts_cleaned"].get(value, 0),
                stats[f"{dimension}_counts_chunks"].get(value, 0),
            ])
    with missing_output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["field", "missing_count", "record_count", "missing_ratio"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(missing)
    print(json.dumps({"raw": len(raw), "cleaned": len(documents), "chunks": len(chunks), "statistics": str(json_output)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
