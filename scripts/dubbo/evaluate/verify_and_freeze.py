#!/usr/bin/env python3
"""Cross-verify AI-authored candidates against raw records and freeze accepted rows."""

from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import json
import math
import pathlib
import re
from typing import Any, Iterable


REQUIRED_FIELDS = {
    "id", "question", "question_type", "difficulty", "golden_points",
    "golden_document_ids", "golden_urls", "expected_repository",
    "expected_issue_or_pr", "allow_refusal", "manual_rubric", "split",
    "verifier_status", "verifier_notes",
}
JWT_RE = re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b")
KNOWN_SECRET_RE = re.compile(r"\b(?:gh[oprsu]_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9_-]{20,})\b")


def read_jsonl(path: pathlib.Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_jsonl(path: pathlib.Path, rows: Iterable[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows), encoding="utf-8")


def write_json(path: pathlib.Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def sha256(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def stable_key(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def redact(text: str) -> str:
    text = JWT_RE.sub("<REDACTED_JWT_EXAMPLE>", text or "")
    return KNOWN_SECRET_RE.sub("<REDACTED_SECRET_EXAMPLE>", text)


def clean_text(value: str) -> str:
    value = re.sub(r"```[^\n]*\n", "\n", value or "")
    value = value.replace("```", " ")
    value = re.sub(r"<[^>]+>", " ", value)
    value = re.sub(r"!\[[^]]*]\([^)]*\)", " ", value)
    value = re.sub(r"\[([^]]+)]\([^)]*\)", r"\1", value)
    return re.sub(r"\s+", " ", value).strip()


def normalized_title(value: str) -> str:
    return re.sub(r"[^0-9a-z\u4e00-\u9fff]+", " ", value.casefold()).strip()


def verify_candidate(row: dict[str, Any], raw_by_id: dict[str, dict[str, Any]],
                     processed_by_id: dict[str, dict[str, Any]],
                     chunks_by_id: dict[str, dict[str, Any]], raw_search: str) -> tuple[str, list[str]]:
    failures: list[str] = []
    missing_fields = sorted(REQUIRED_FIELDS - row.keys())
    if missing_fields:
        failures.append("missing required fields: " + ", ".join(missing_fields))
    if not str(row.get("question") or "").strip():
        failures.append("empty question")
    if not row.get("golden_points"):
        failures.append("empty golden_points")

    if row.get("allow_refusal"):
        if row.get("golden_document_ids") or row.get("golden_urls") or row.get("golden_chunk_ids"):
            failures.append("refusal sample contains golden evidence identifiers")
        absent = [str(term).casefold() for term in row.get("absence_terms", []) if str(term).strip()]
        if not absent:
            failures.append("refusal sample has no independently checkable absence term")
        present = [term for term in absent if term in raw_search]
        if present:
            failures.append("claimed-absent terms occur in raw corpus: " + ", ".join(present))
        status = "verified_absent" if not failures else "disputed"
        return status, failures

    doc_ids = row.get("golden_document_ids") or []
    checks = row.get("evidence_checks") or []
    if not doc_ids:
        failures.append("answerable sample has no golden_document_ids")
    if len(checks) != len(doc_ids):
        failures.append("evidence_checks and golden_document_ids length mismatch")
    if row.get("golden_urls") != [check.get("url") for check in checks]:
        failures.append("golden_urls do not preserve evidence_check order")

    reopened_texts: list[str] = []
    for check in checks:
        raw_id = check.get("raw_id")
        raw = raw_by_id.get(raw_id)
        processed = processed_by_id.get(raw_id)
        if raw is None:
            failures.append(f"raw record not found: {raw_id}")
            continue
        if processed is None:
            failures.append(f"processed record not found: {raw_id}")
            continue
        for field in ("url", "repository", "source_type", "number", "state", "release_tag"):
            if check.get(field) != raw.get(field):
                failures.append(f"raw field mismatch for {raw_id}: {field}")
            if check.get(field) != processed.get(field):
                failures.append(f"processed field mismatch for {raw_id}: {field}")
        url = str(check.get("url") or "")
        if not url.startswith("https://"):
            failures.append(f"non-public evidence URL for {raw_id}")
        evidence_excerpt = clean_text(str(check.get("evidence_excerpt") or ""))
        raw_body = clean_text(redact(str(raw.get("body") or "")))
        reopened_texts.append(redact(str(raw.get("title") or "") + " " + str(raw.get("body") or "")).casefold())
        if not evidence_excerpt:
            failures.append(f"empty evidence excerpt for {raw_id}")
        elif evidence_excerpt not in raw_body:
            failures.append(f"evidence excerpt not found after raw-body reopen/redaction: {raw_id}")

        title = normalized_title(str(raw.get("title") or ""))
        question = normalized_title(str(row.get("question") or ""))
        if len(title) >= 20 and title in question:
            failures.append(f"question copies full source title: {raw_id}")

    reopened_text = "\n".join(reopened_texts)
    for term in row.get("required_evidence_terms") or []:
        if str(term).casefold() not in reopened_text:
            failures.append(f"required evidence term absent after raw reopen: {term}")

    for chunk_id in row.get("golden_chunk_ids") or []:
        chunk = chunks_by_id.get(chunk_id)
        if chunk is None:
            failures.append(f"golden chunk not found: {chunk_id}")
        elif chunk.get("raw_id") not in doc_ids:
            failures.append(f"golden chunk links outside golden documents: {chunk_id}")
    if not row.get("golden_chunk_ids"):
        failures.append("answerable sample has no golden_chunk_ids")

    status = "cross_verified" if not failures else "disputed"
    return status, failures


def distribution(rows: list[dict[str, Any]], field: str) -> dict[str, int]:
    return dict(sorted(collections.Counter(str(row.get(field)) for row in rows).items()))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidates", default="datasets/evaluation/candidate/candidates.jsonl")
    parser.add_argument("--raw", nargs="+", default=["datasets/raw/github-records.jsonl", "datasets/raw/git-documents.jsonl"])
    parser.add_argument("--documents", default="datasets/processed/documents.jsonl")
    parser.add_argument("--chunks", default="datasets/processed/chunks.jsonl")
    parser.add_argument("--output-root", default="datasets/evaluation")
    parser.add_argument("--manifest", default="datasets/manifests/dubbo-evaluation-frozen.json")
    parser.add_argument("--frozen-at", required=True, help="Fixed ISO-8601 UTC timestamp used for reproducible reruns")
    args = parser.parse_args()

    candidate_path = pathlib.Path(args.candidates)
    raw_paths = [pathlib.Path(value) for value in args.raw]
    document_path = pathlib.Path(args.documents)
    chunk_path = pathlib.Path(args.chunks)
    output_root = pathlib.Path(args.output_root)
    manifest_path = pathlib.Path(args.manifest)

    candidates = read_jsonl(candidate_path)
    raw_rows = [row for path in raw_paths for row in read_jsonl(path)]
    processed_rows = read_jsonl(document_path)
    chunks = read_jsonl(chunk_path)
    raw_by_id = {row["raw_id"]: row for row in raw_rows}
    processed_by_id = {row["raw_id"]: row for row in processed_rows}
    chunks_by_id = {row["chunk_id"]: row for row in chunks}
    raw_search = "\n".join(json.dumps(row, ensure_ascii=False, sort_keys=True) for row in raw_rows).casefold()

    verified: list[dict[str, Any]] = []
    for row in candidates:
        updated = dict(row)
        status, failures = verify_candidate(updated, raw_by_id, processed_by_id, chunks_by_id, raw_search)
        updated["verifier_status"] = status
        updated["verifier_notes"] = (
            "Independent verifier reopened the frozen raw record(s), matched metadata, URL, redacted body excerpt, "
            "processed document and golden chunk linkage."
            if not failures and status == "cross_verified" else
            "Independent verifier searched all frozen raw records and found every declared absence term absent."
            if not failures and status == "verified_absent" else
            "Disputed: " + "; ".join(failures)
        )
        verified.append(updated)

    verified_path = output_root / "candidate" / "verified-candidates.jsonl"
    write_jsonl(verified_path, verified)
    accepted = [row for row in verified if row["verifier_status"] in {"cross_verified", "verified_absent"}]
    if len(accepted) < 80:
        raise RuntimeError(f"only {len(accepted)} independently verified candidates; need at least 80")

    # Stable 30/70 assignment over the accepted frozen set; no model output influences the split.
    ordered = sorted(accepted, key=lambda row: stable_key("dubbo-rag-eval-v1:" + row["id"]))
    tune_count = round(len(ordered) * 0.30)
    tune_ids = {row["id"] for row in ordered[:tune_count]}
    frozen = []
    for row in sorted(accepted, key=lambda item: item["id"]):
        updated = dict(row)
        updated["split"] = "tune" if row["id"] in tune_ids else "test"
        frozen.append(updated)
    tune = [row for row in frozen if row["split"] == "tune"]
    test = [row for row in frozen if row["split"] == "test"]

    frozen_dir = output_root / "frozen"
    all_path = frozen_dir / "all.jsonl"
    tune_path = frozen_dir / "tune.jsonl"
    test_path = frozen_dir / "test.jsonl"
    write_jsonl(all_path, frozen)
    write_jsonl(tune_path, tune)
    write_jsonl(test_path, test)

    # User review scope: every hard/refusal row plus a stable >=20% sample of all remaining rows.
    mandatory = [row for row in frozen if row["difficulty"] == "hard" or row["allow_refusal"]]
    remaining = [row for row in frozen if row not in mandatory]
    extra_count = math.ceil(len(remaining) * 0.20)
    extra_ids = {row["id"] for row in sorted(remaining, key=lambda item: stable_key("review-v1:" + item["id"]))[:extra_count]}
    review_rows = [row for row in frozen if row in mandatory or row["id"] in extra_ids]
    checklist_path = frozen_dir / "review-checklist.csv"
    checklist_path.parent.mkdir(parents=True, exist_ok=True)
    with checklist_path.open("w", encoding="utf-8", newline="") as handle:
        fields = ["id", "question", "question_type", "difficulty", "allow_refusal", "golden_urls", "review_scope", "reviewer_status", "reviewer_notes"]
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in review_rows:
            scopes = []
            if row["difficulty"] == "hard":
                scopes.append("all_hard")
            if row["allow_refusal"]:
                scopes.append("all_unanswerable")
            if row["id"] in extra_ids:
                scopes.append("stable_20_percent_of_remaining")
            writer.writerow({
                "id": row["id"], "question": row["question"], "question_type": row["question_type"],
                "difficulty": row["difficulty"], "allow_refusal": str(row["allow_refusal"]).lower(),
                "golden_urls": " | ".join(row["golden_urls"]), "review_scope": " | ".join(scopes),
                "reviewer_status": "pending", "reviewer_notes": "",
            })

    disputed = [row for row in verified if row["verifier_status"] == "disputed"]
    statistics = {
        "candidate_count": len(candidates),
        "verified_count": len(accepted),
        "disputed_count": len(disputed),
        "tune_count": len(tune),
        "test_count": len(test),
        "question_type_counts": distribution(frozen, "question_type"),
        "difficulty_counts": distribution(frozen, "difficulty"),
        "split_counts": distribution(frozen, "split"),
        "verifier_status_counts": distribution(verified, "verifier_status"),
        "allow_refusal_counts": distribution(frozen, "allow_refusal"),
        "review_checklist_count": len(review_rows),
        "review_remaining_population": len(remaining),
        "review_remaining_sample_count": extra_count,
        "review_remaining_sample_ratio": (extra_count / len(remaining)) if remaining else 1.0,
        "disputed_ids": [row["id"] for row in disputed],
    }
    statistics_path = output_root / "statistics.json"
    write_json(statistics_path, statistics)

    artifact_paths = [candidate_path, verified_path, all_path, tune_path, test_path, checklist_path, statistics_path, document_path, chunk_path, *raw_paths]
    manifest = {
        "schema_version": 1,
        "dataset_id": "dubbo-rag-evaluation-v1",
        "evaluation_label": "AI-built and independently cross-verified candidate evaluation set; not a human evaluation set",
        "frozen_at": args.frozen_at,
        "user_confirmed": False,
        "standard_answers_frozen": True,
        "split_policy": "stable SHA-256 ordering; 30% tune and 70% test over accepted candidates",
        "verification_policy": "reopen frozen raw JSONL; match source metadata/URL/redacted body excerpt and processed/chunk linkage; absence checks search every raw record",
        "candidate_generation": "deterministic AI-authored templates grounded only in frozen corpus metadata and excerpts",
        "counts": statistics,
        "artifacts": {str(path): {"sha256": sha256(path), "bytes": path.stat().st_size} for path in artifact_paths},
    }
    write_json(manifest_path, manifest)
    print(json.dumps({
        "verified": len(accepted), "disputed": len(disputed), "tune": len(tune), "test": len(test),
        "review_checklist": len(review_rows), "manifest": str(manifest_path),
    }, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
