#!/usr/bin/env python3
"""Assemble the phase-level corpus manifest from generated component manifests."""

from __future__ import annotations

import json
import pathlib
import sys


def load(path: str):
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))


def main() -> int:
    git_sources = load("datasets/manifests/git-sources.json")
    github = load("datasets/manifests/github-collection.json")
    chunking = load("datasets/manifests/chunking.json")
    cleaning = load("datasets/statistics/cleaning-report.json")
    statistics = load("datasets/statistics/corpus-statistics.json")
    imported = load("datasets/manifests/ragent-import.json") if pathlib.Path("datasets/manifests/ragent-import.json").exists() else None
    manifest = {
        "schema_version": 1,
        "corpus_name": "apache-dubbo-domain-rag-bounded-2026-07-15",
        "collected_at": git_sources["collected_at"],
        "sources": {
            "git_documents": git_sources,
            "github_issues_pull_requests_releases": github,
        },
        "pipeline": {
            "cleaning": cleaning,
            "chunking": chunking,
            "statistics": "datasets/statistics/corpus-statistics.json",
            "hashes": "evidence/hashes/corpus-sha256.json",
        },
        "counts": {
            "raw_records": statistics["raw_records"],
            "cleaned_records": statistics["cleaned_records"],
            "filtered_records": statistics["filtered_records"],
            "chunks": statistics["chunks"],
            "releases": statistics["release_count"],
        },
        "ragent_import": imported,
        "completeness_statement": "bounded reproducible snapshot, not full Apache Dubbo history",
    }
    output = pathlib.Path("datasets/manifests/corpus-manifest.json")
    output.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(output), "counts": manifest["counts"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
