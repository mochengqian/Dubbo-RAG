#!/usr/bin/env python3
"""Clean raw Dubbo records, filter comments, normalize fields, and resolve links."""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import pathlib
import re
import sys
from typing import Any


BOT_NAMES = {"dependabot", "github-actions", "asf-yetusbot", "dubbo-bot", "codecov"}
TRIVIAL_COMMENT = re.compile(r"^\s*(?:\+?1|\+1\s*[.!]?|same(?: issue)?|me too|ditto|thanks?|thx|lgtm|ping|bump|any update\??)\s*[.!]?\s*$", re.I)
TECHNICAL_SIGNAL = re.compile(
    r"(?:root cause|caused by|stack trace|exception|error|fix(?:ed)?|workaround|version|release|commit|config|yaml|properties|registry|protocol|timeout|panic|reproduc|backport|cherry-pick|\bPR\b|#\d+)",
    re.I,
)
VERSION_RE = re.compile(r"(?<![\w.])v?(\d+\.\d+(?:\.\d+)?(?:[-._][0-9A-Za-z.-]+)?)(?![\w.])")
CONFIG_RE = re.compile(r"\b(?:dubbo(?:\.[A-Za-z0-9_-]+)+|DUBBO(?:_[A-Z0-9]+)+)\b")
QUALIFIED_CLASS_RE = re.compile(r"\b(?:[a-z_][\w]*\.){2,}[A-Z][A-Za-z0-9_$]*\b")
CLASS_RE = re.compile(r"\b[A-Z][A-Za-z0-9_$]*(?:Exception|Error|Config|Service|Client|Server|Manager|Factory)\b")
EXCEPTION_RE = re.compile(r"\b(?:[A-Za-z_][\w]*\.)*[A-Z][A-Za-z0-9_$]*(?:Exception|Error)\b")
REFERENCE_RE = re.compile(r"(?i)(?:(?:issue|issues|pr|pull request)\s*)?#(\d+)|\b(?:issue|pr|pull request)\s+(\d+)\b")
JWT_RE = re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b")
KNOWN_SECRET_RE = re.compile(r"\b(?:gh[oprsu]_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9_-]{20,})\b")


def read_jsonl(path: pathlib.Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def is_bot(author: str | None) -> bool:
    if not author:
        return False
    lowered = author.lower()
    return lowered.endswith("[bot]") or lowered in BOT_NAMES or lowered.endswith("-bot")


def redact_secrets(text: str, counters: collections.Counter[str]) -> str:
    text, jwt_count = JWT_RE.subn("<REDACTED_JWT_EXAMPLE>", text)
    text, secret_count = KNOWN_SECRET_RE.subn("<REDACTED_SECRET_EXAMPLE>", text)
    counters["redacted_jwt_example"] += jwt_count
    counters["redacted_known_secret_example"] += secret_count
    return text


def clean_comments(comments: list[dict[str, Any]], counters: collections.Counter[str]) -> list[dict[str, Any]]:
    retained = []
    seen_status: set[str] = set()
    for comment in comments:
        body = redact_secrets(str(comment.get("body") or ""), counters).strip()
        author = comment.get("author")
        if is_bot(author):
            counters["bot_comment"] += 1
            continue
        if not body:
            counters["empty_comment"] += 1
            continue
        if TRIVIAL_COMMENT.fullmatch(body) or len(body) < 8:
            counters["trivial_comment"] += 1
            continue
        association = str(comment.get("author_association") or "").upper()
        maintainer = association in {"OWNER", "MEMBER", "COLLABORATOR"}
        technical = bool(TECHNICAL_SIGNAL.search(body))
        if not maintainer and not technical and len(body) < 120:
            counters["nontechnical_short_comment"] += 1
            continue
        status_key = re.sub(r"\s+", " ", body.lower())
        if status_key in seen_status:
            counters["duplicate_comment"] += 1
            continue
        seen_status.add(status_key)
        retained.append({**comment, "body": body, "maintainer": maintainer, "technical_signal": technical})
        counters["retained_comment"] += 1
    return retained


def references(text: str) -> list[int]:
    values = set()
    for match in REFERENCE_RE.finditer(text):
        value = match.group(1) or match.group(2)
        if value:
            values.add(int(value))
    return sorted(values)


def normalize_record(record: dict[str, Any], counters: collections.Counter[str]) -> dict[str, Any] | None:
    title = redact_secrets(str(record.get("title") or ""), counters).strip()
    body = redact_secrets(str(record.get("body") or ""), counters).replace("\x00", "").strip()
    retained_comments = clean_comments(record.get("comments") or [], counters)
    if not title and not body and not retained_comments:
        counters["empty_record"] += 1
        return None
    comment_text = "\n\n".join(str(item["body"]) for item in retained_comments)
    searchable = "\n".join((title, body, comment_text))
    versions = sorted({match.group(1).lower().replace("_", "-") for match in VERSION_RE.finditer(searchable)})
    config_keys = sorted(set(CONFIG_RE.findall(searchable)))
    class_names = sorted(set(QUALIFIED_CLASS_RE.findall(searchable)) | set(CLASS_RE.findall(searchable)))
    exception_names = sorted(set(EXCEPTION_RE.findall(searchable)))
    linked_numbers = references(searchable)
    explicit_closing = [int(item) for item in record.get("closing_issue_numbers") or [] if item is not None]
    raw_id = str(record["raw_id"])
    normalized = {
        **record,
        "raw_id": raw_id,
        "title": title,
        "body": body,
        "comments": retained_comments,
        "comments_filtered": max(0, int(record.get("comments_collected") or len(record.get("comments") or [])) - len(retained_comments)),
        "normalized_repository": str(record.get("repository") or "").lower(),
        "normalized_versions": versions,
        "config_keys": config_keys,
        "class_names": class_names,
        "exception_names": exception_names,
        "referenced_numbers": linked_numbers,
        "closing_issue_numbers": sorted(set(explicit_closing)),
        "related_release_tags": [],
        "content_sha256": hashlib.sha256(searchable.encode("utf-8")).hexdigest(),
    }
    return normalized


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--inputs", nargs="+", default=["datasets/raw/git-documents.jsonl", "datasets/raw/github-records.jsonl"])
    parser.add_argument("--output", default="datasets/processed/documents.jsonl")
    parser.add_argument("--report", default="datasets/statistics/cleaning-report.json")
    args = parser.parse_args()
    output = pathlib.Path(args.output)
    report_path = pathlib.Path(args.report)
    output.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)

    raw_records = []
    input_counts = {}
    for value in args.inputs:
        path = pathlib.Path(value)
        records = read_jsonl(path)
        input_counts[str(path)] = len(records)
        raw_records.extend(records)

    counters: collections.Counter[str] = collections.Counter()
    by_raw_id: dict[str, dict[str, Any]] = {}
    for raw in raw_records:
        normalized = normalize_record(raw, counters)
        if normalized is None:
            continue
        raw_id = normalized["raw_id"]
        if raw_id in by_raw_id:
            counters["duplicate_raw_id"] += 1
            continue
        by_raw_id[raw_id] = normalized

    content_seen: dict[tuple[str, str], str] = {}
    records = []
    for record in by_raw_id.values():
        key = (record["normalized_repository"], record["content_sha256"])
        if key in content_seen:
            counters["duplicate_content"] += 1
            continue
        content_seen[key] = record["raw_id"]
        records.append(record)

    releases_by_repo: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    for record in records:
        if record.get("source_type") == "release":
            releases_by_repo[record["normalized_repository"]].append(record)
    for release_list in releases_by_repo.values():
        for release in release_list:
            mentioned = set(release.get("referenced_numbers") or [])
            if not mentioned:
                continue
            for candidate in records:
                if candidate["normalized_repository"] != release["normalized_repository"]:
                    continue
                if candidate.get("source_type") == "pull_request" and candidate.get("number") in mentioned:
                    candidate["related_release_tags"].append(release.get("release_tag"))

    records.sort(key=lambda item: (item["normalized_repository"], str(item.get("source_type")), str(item.get("source_id"))))
    with output.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
    report = {
        "schema_version": 1,
        "inputs": input_counts,
        "raw_records": len(raw_records),
        "cleaned_records": len(records),
        "filtered_records": len(raw_records) - len(records),
        "reason_counts": dict(sorted(counters.items())),
        "rules": {
            "bots": "author login ending [bot]/-bot or known automation account",
            "trivial": "exact low-information acknowledgements such as +1, same issue, thanks, LGTM, or <8 characters",
            "technical": "retain maintainer comments or non-maintainer comments with technical signals/at least 120 characters",
            "deduplication": "raw_id first, then exact normalized title/body/retained-comment SHA-256 within repository",
            "secret_examples": "preserve raw source, but redact JWT and known provider token formats from processed text",
        },
    }
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"raw": len(raw_records), "cleaned": len(records), "output": str(output), "report": str(report_path)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
