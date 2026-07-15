#!/usr/bin/env python3
"""Validate frozen Dubbo evaluation artifacts and their manifest hashes."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import pathlib


REQUIRED_FIELDS = {
    "id", "question", "question_type", "difficulty", "golden_points",
    "golden_document_ids", "golden_urls", "expected_repository",
    "expected_issue_or_pr", "allow_refusal", "manual_rubric", "split",
    "verifier_status", "verifier_notes",
}


def read_jsonl(path: pathlib.Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def sha256(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", default="datasets/manifests/dubbo-evaluation-frozen-v3.json")
    parser.add_argument("--frozen-root", default="datasets/evaluation/v3/frozen")
    args = parser.parse_args()

    manifest_path = pathlib.Path(args.manifest)
    frozen_root = pathlib.Path(args.frozen_root)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    all_rows = read_jsonl(frozen_root / "all.jsonl")
    tune_rows = read_jsonl(frozen_root / "tune.jsonl")
    test_rows = read_jsonl(frozen_root / "test.jsonl")
    with (frozen_root / "review-checklist.csv").open(encoding="utf-8", newline="") as handle:
        checklist = list(csv.DictReader(handle))

    require(len(all_rows) >= 80, "frozen evaluation set must contain at least 80 rows")
    require(len(all_rows) == len(tune_rows) + len(test_rows), "split counts do not add up")
    require(len(tune_rows) == round(len(all_rows) * 0.30), "tune split is not stable 30% allocation")
    require(len(test_rows) == len(all_rows) - len(tune_rows), "test split is not the 70% remainder")
    all_ids = [row["id"] for row in all_rows]
    tune_ids = {row["id"] for row in tune_rows}
    test_ids = {row["id"] for row in test_rows}
    require(len(all_ids) == len(set(all_ids)), "duplicate frozen ids")
    require(len(all_rows) == len({row["question"].strip().casefold() for row in all_rows}), "duplicate frozen questions")
    require(not tune_ids & test_ids, "tune/test overlap")
    require(set(all_ids) == tune_ids | test_ids, "tune/test union differs from all.jsonl")

    for row in all_rows:
        require(not (REQUIRED_FIELDS - row.keys()), f"{row.get('id')} missing required fields")
        require(row["split"] in {"tune", "test"}, f"{row['id']} invalid split")
        require(row["verifier_status"] in {"cross_verified", "verified_absent"}, f"{row['id']} was not verified")
        require(bool(row["golden_points"]), f"{row['id']} has no golden points")
        if row["allow_refusal"]:
            require(not row["golden_document_ids"] and not row["golden_urls"], f"{row['id']} refusal has golden evidence")
            require(row["verifier_status"] == "verified_absent", f"{row['id']} refusal lacks absence verification")
        else:
            require(bool(row["golden_document_ids"]), f"{row['id']} answerable row has no golden documents")
            require(bool(row["golden_urls"]), f"{row['id']} answerable row has no golden URLs")
            require(bool(row.get("golden_chunk_ids")), f"{row['id']} answerable row has no golden chunks")
            require(all(url.startswith("https://") for url in row["golden_urls"]), f"{row['id']} has non-public URL")

    checklist_ids = {row["id"] for row in checklist}
    hard_ids = {row["id"] for row in all_rows if row["difficulty"] == "hard"}
    refusal_ids = {row["id"] for row in all_rows if row["allow_refusal"]}
    require(hard_ids <= checklist_ids, "not every hard row is in review checklist")
    require(refusal_ids <= checklist_ids, "not every refusal row is in review checklist")
    remaining_ids = set(all_ids) - (hard_ids | refusal_ids)
    sampled_remaining = checklist_ids & remaining_ids
    require(not remaining_ids or len(sampled_remaining) / len(remaining_ids) >= 0.20,
            "review checklist samples less than 20% of remaining rows")
    require(all(row["reviewer_status"] == "pending" for row in checklist), "review checklist was unexpectedly marked reviewed")

    for name, metadata in manifest["artifacts"].items():
        path = pathlib.Path(name)
        require(path.exists(), f"manifest artifact missing: {name}")
        require(path.stat().st_size == metadata["bytes"], f"manifest byte count mismatch: {name}")
        require(sha256(path) == metadata["sha256"], f"manifest SHA-256 mismatch: {name}")
    require(manifest["standard_answers_frozen"] is True, "manifest does not freeze standard answers")
    require(manifest["user_confirmed"] is False, "dataset must remain unconfirmed until user review")
    require("not a human evaluation set" in manifest["evaluation_label"], "dataset label overclaims human review")
    require(manifest["counts"]["verified_count"] == len(all_rows), "manifest verified count mismatch")
    require(manifest["counts"]["tune_count"] == len(tune_rows), "manifest tune count mismatch")
    require(manifest["counts"]["test_count"] == len(test_rows), "manifest test count mismatch")

    print(json.dumps({
        "status": "valid", "frozen_count": len(all_rows), "tune_count": len(tune_rows),
        "test_count": len(test_rows), "review_checklist_count": len(checklist),
        "manifest_sha256": sha256(manifest_path),
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
