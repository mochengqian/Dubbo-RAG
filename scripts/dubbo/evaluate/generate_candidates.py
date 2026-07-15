#!/usr/bin/env python3
"""Generate a deterministic AI-authored Dubbo evaluation candidate pool from frozen corpus facts."""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
from collections import defaultdict
from typing import Any, Iterable


QUESTION_TYPES = {
    "config_usage",
    "fault_localization",
    "version_compatibility",
    "issue_pr_tracking",
    "cross_repository_relationship",
    "unanswerable",
}
VALID_VERSION = re.compile(r"^\d+\.\d+(?:\.\d+)?(?:[-._][0-9A-Za-z.-]+)?$")
VALID_CONFIG = re.compile(r"^dubbo(?:\.[a-z][a-z0-9_-]*){2,}$")
FAULT_TERMS = re.compile(r"(?i)error|exception|panic|fail|npe|timeout|crash|报错|异常|失败")
VERSION_TERMS = re.compile(r"(?i)compatib|support|version|版本|migration|upgrade|difference|behavior")
FAULT_TITLE = re.compile(
    r"(?i)\b(?:bug|error|exception|panic|fail(?:ed|ure|s)?|timeout|crash|deadlock)\b|报错|异常|失败|无法|不能|不生效"
)


def read_jsonl(path: pathlib.Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_jsonl(path: pathlib.Path, rows: Iterable[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows), encoding="utf-8")


def stable_key(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def clean_text(value: str) -> str:
    # Preserve fenced code content because Dubbo configuration keys commonly live in YAML/properties blocks.
    value = re.sub(r"```[^\n]*\n", "\n", value or "")
    value = value.replace("```", " ")
    value = re.sub(r"<[^>]+>", " ", value)
    value = re.sub(r"!\[[^]]*]\([^)]*\)", " ", value)
    value = re.sub(r"\[([^]]+)]\([^)]*\)", r"\1", value)
    return re.sub(r"\s+", " ", value).strip()


def excerpt(body: str, terms: list[str], limit: int = 220) -> str:
    text = clean_text(body)
    if not text:
        return ""
    lower = text.lower()
    positions = [lower.find(term.lower()) for term in terms if term and lower.find(term.lower()) >= 0]
    center = min(positions) if positions else 0
    start = max(0, center - limit // 3)
    end = min(len(text), start + limit)
    start = 0 if start < 20 else start
    return text[start:end].strip()


def valid_config_key(key: str) -> bool:
    if key.startswith("DUBBO_"):
        return True
    if not VALID_CONFIG.fullmatch(key):
        return False
    blocked = (".apache.org", ".quickstart.", ".sample.", ".samples.", ".demo.")
    return not any(item in key for item in blocked) and not key.endswith(".xxx")


def valid_versions(row: dict[str, Any]) -> list[str]:
    versions = []
    for value in row.get("normalized_versions", []):
        normalized = str(value).lstrip("v")
        if VALID_VERSION.fullmatch(normalized) and normalized not in versions:
            versions.append(normalized)
    return versions


def chunk_ids(by_raw_chunks: dict[str, list[dict[str, Any]]], raw_ids: list[str], terms: list[str]) -> list[str]:
    selected: list[str] = []
    for raw_id in raw_ids:
        chunks = by_raw_chunks.get(raw_id, [])
        matching = [
            chunk for chunk in chunks
            if any(term.lower() in chunk.get("content", "").lower() for term in terms if term)
        ]
        for chunk in (matching or chunks)[:2]:
            if chunk["chunk_id"] not in selected:
                selected.append(chunk["chunk_id"])
    return selected


class CandidateBuilder:
    def __init__(self, by_raw_chunks: dict[str, list[dict[str, Any]]]):
        self.by_raw_chunks = by_raw_chunks
        self.rows: list[dict[str, Any]] = []
        self.counters: dict[str, int] = defaultdict(int)
        self.questions: set[str] = set()

    def add(self, question_type: str, question: str, difficulty: str,
            docs: list[dict[str, Any]], golden_points: list[str], rubric: str,
            expected_repository: str | list[str] | None = None,
            expected_issue_or_pr: str | list[str] | None = None,
            allow_refusal: bool = False, terms: list[str] | None = None,
            absence_terms: list[str] | None = None,
            required_evidence_terms: list[str] | None = None) -> None:
        assert question_type in QUESTION_TYPES
        normalized_question = re.sub(r"\s+", " ", question).strip().casefold()
        if normalized_question in self.questions:
            return
        self.questions.add(normalized_question)
        self.counters[question_type] += 1
        prefix = {
            "config_usage": "cfg",
            "fault_localization": "fault",
            "version_compatibility": "ver",
            "issue_pr_tracking": "track",
            "cross_repository_relationship": "cross",
            "unanswerable": "none",
        }[question_type]
        identifier = f"dubbo-eval-{prefix}-{self.counters[question_type]:03d}"
        raw_ids = [doc["raw_id"] for doc in docs]
        urls = [doc["url"] for doc in docs]
        evidence_terms = terms or []
        checks = [{
            "raw_id": doc["raw_id"],
            "url": doc["url"],
            "repository": doc["repository"],
            "source_type": doc["source_type"],
            "number": doc.get("number"),
            "state": doc.get("state"),
            "release_tag": doc.get("release_tag"),
            "evidence_excerpt": excerpt(doc.get("body", ""), evidence_terms),
        } for doc in docs]
        row = {
            "id": identifier,
            "question": question,
            "question_type": question_type,
            "difficulty": difficulty,
            "golden_points": golden_points,
            "golden_document_ids": raw_ids,
            "golden_chunk_ids": chunk_ids(self.by_raw_chunks, raw_ids, evidence_terms),
            "golden_urls": urls,
            "expected_repository": expected_repository,
            "expected_issue_or_pr": expected_issue_or_pr,
            "allow_refusal": allow_refusal,
            "manual_rubric": rubric,
            "split": "unassigned",
            "verifier_status": "pending",
            "verifier_notes": "Pending independent raw-record verification.",
            "evidence_checks": checks,
            "absence_terms": absence_terms or [],
            "required_evidence_terms": required_evidence_terms or [],
            "generation_method": "AI-authored deterministic template grounded in frozen corpus metadata and excerpts",
        }
        self.rows.append(row)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--documents", default="datasets/processed/documents.jsonl")
    parser.add_argument("--chunks", default="datasets/processed/chunks.jsonl")
    parser.add_argument("--output", default="datasets/evaluation/candidate/candidates.jsonl")
    args = parser.parse_args()

    documents = read_jsonl(pathlib.Path(args.documents))
    chunks = read_jsonl(pathlib.Path(args.chunks))
    by_raw_chunks: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for chunk in chunks:
        by_raw_chunks[chunk["raw_id"]].append(chunk)
    for value in by_raw_chunks.values():
        value.sort(key=lambda item: item["chunk_index"])
    builder = CandidateBuilder(by_raw_chunks)

    # 24 configuration questions, including same-prefix distractor pairs for the hard subset.
    config_options: list[tuple[str, dict[str, Any]]] = []
    seen_keys: set[str] = set()
    for doc in sorted(documents, key=lambda row: stable_key(row["raw_id"])):
        for key in doc.get("config_keys", []):
            if valid_config_key(key) and key not in seen_keys and key.lower() in doc.get("body", "").lower():
                seen_keys.add(key)
                config_options.append((key, doc))
    prefix_groups: dict[str, list[str]] = defaultdict(list)
    for key, _ in config_options:
        prefix_groups[key.rsplit(".", 1)[0] if "." in key else key.split("_", 2)[0]].append(key)
    for index, (key, doc) in enumerate(config_options[:24]):
        difficulty = ("easy", "medium", "hard")[index // 8]
        siblings = [candidate for candidate in prefix_groups[key.rsplit(".", 1)[0] if "." in key else key.split("_", 2)[0]] if candidate != key]
        distractor = siblings[0] if siblings else None
        suffix = f" Distinguish it from `{distractor}`." if difficulty == "hard" and distractor else ""
        evidence = excerpt(doc["body"], [key])
        builder.add(
            "config_usage",
            f"According to the frozen {doc['repository']} material, how is `{key}` represented or used?{suffix}",
            difficulty,
            [doc],
            [f"The evidence explicitly contains `{key}`.", f"Evidence excerpt: {evidence}"],
            "Full credit requires the exact key, a use/representation supported by the excerpt, and no claims from a similarly named key.",
            expected_repository=doc["repository"], terms=[key, distractor or ""],
            required_evidence_terms=[key],
        )

    # Failure questions are restricted to Issues whose titles themselves carry a failure/error signal.
    # This intentionally excludes dependency-update PR changelogs that merely contain words such as "fail".
    faults = [row for row in documents if row["source_type"] == "issue"
              and row.get("number") is not None and FAULT_TITLE.search(row.get("title", ""))]
    faults.sort(key=lambda row: stable_key(row["raw_id"]))
    for index, doc in enumerate(faults[:18]):
        title_body = doc.get("title", "") + " " + doc.get("body", "")
        signature = next(
            (name for name in doc.get("exception_names", []) if name.casefold() in title_body.casefold()),
            "the reported failure",
        )
        evidence = excerpt(doc["body"], [signature, "error", "fail", "异常", "失败"])
        tracked = f"{doc['source_type']} #{doc['number']}"
        builder.add(
            "fault_localization",
            f"While tracing `{signature}` in {doc['repository']} {tracked}, what failure evidence is recorded and what is the item's state?",
            "hard" if index >= 9 else "medium",
            [doc],
            [f"Tracked item: {tracked} in {doc['repository']}.", f"Recorded state: {doc['state']}.", f"Evidence excerpt: {evidence}"],
            "Full credit requires the correct repository, item type/number, recorded state, and only failure details present in the source.",
            expected_repository=doc["repository"], expected_issue_or_pr=tracked,
            terms=[signature, str(doc["number"])],
            required_evidence_terms=[] if signature == "the reported failure" else [signature],
        )

    # Curated semantic cases prevent IP addresses, license versions and dependency changelogs from
    # masquerading as Dubbo compatibility statements. Claims are copied as bounded paraphrases of
    # the selected frozen source; the independent verifier still reopens the raw body.
    version_cases = [
        ("content/zh-cn/overview/mannual/java-sdk/reference-manual/config/spring/spring-boot.md",
         "How do the documented Spring Boot compatibility ranges differ for Dubbo 3.3.x/3.2.x versus 3.1.x/2.7.x?",
         ["3.3.x", "3.2.x", "3.1.x", "2.7.x"],
         "Dubbo 3.3.x and 3.2.x list Spring Boot [1.x, 3.x), while 3.1.x and 2.7.x list [1.x, 2.x)."),
        ("content/zh-cn/overview/mannual/java-sdk/reference-manual/faq/1/1.md",
         "What changed in Dubbo 3.1.7 for the ZooKeeper address check triggered by service group or version mismatch?",
         ["3.1.7", "取消此检查"],
         "The check was removed in 3.1.7; the document says the warning can be ignored and identifies group/version mismatch as the cause."),
        ("content/zh-cn/overview/mannual/java-sdk/reference-manual/faq/1/36.md",
         "Where should users of Dubbo 3.1.4 or 3.2.0-beta.3 and earlier look up the former meaning of error code 1-36?",
         ["3.1.4", "3.2.0-beta.3", "99-0"],
         "For those versions and earlier, the source redirects the old meaning to error-code document 99-0."),
        ("content/zh-cn/overview/mannual/java-sdk/reference-manual/faq/3/3.md",
         "Where should Dubbo 3.1.4 or 3.2.0-beta.3 and earlier users look up the former meaning of Javassist error code 3-3?",
         ["3.1.4", "3.2.0-beta.3", "3-8"],
         "For those versions and earlier, the source redirects the former meaning to error-code document 3-8."),
        ("content/zh-cn/overview/mannual/java-sdk/reference-manual/faq/4/19.md",
         "What version boundary does the error-code 4-19 page give for its older meaning, and which old code should be consulted?",
         ["3.1.4", "3.2.0-beta.3", "0-2"],
         "For Dubbo 3.1.4, 3.2.0-beta.3 and earlier, the source redirects the former meaning to error-code document 0-2."),
        ("content/zh-cn/overview/mannual/java-sdk/reference-manual/faq/5/21.md",
         "What lifecycle-method version status is documented on the Dubbo error-code 5-21 page?",
         ["3.1", "停止使用"],
         "The page states that the current method stopped being used in version 3.1."),
        ("content/zh-cn/overview/mannual/java-sdk/reference-manual/faq/5/28.md",
         "How does annotation scanning differ before and after Dubbo 2.7.7 according to error-code page 5-28?",
         ["2.7.7", "@Service", "@DubboService"],
         "Before 2.7.7 the scan targets @Service; after that boundary it targets @DubboService."),
        ("content/zh-cn/overview/mannual/java-sdk/reference-manual/faq/6/4.md",
         "Where should Dubbo 3.1.4 or 3.2.0-beta.3 and earlier users look up the former meaning of network error code 6-4?",
         ["3.1.4", "3.2.0-beta.3", "99-0"],
         "For those versions and earlier, the source redirects the old meaning to error-code document 99-0."),
        ("content/zh-cn/overview/mannual/java-sdk/reference-manual/faq/intro.md",
         "From which Dubbo version does the documentation say the linked error-code mechanism was introduced?",
         ["3.1", "错误码机制"],
         "The document says the error-code mechanism was introduced starting with Dubbo 3.1."),
        ("content/zh-cn/overview/mannual/golang-sdk/versions.md",
         "Which maintained Dubbo Go version line does the frozen website documentation target, and what should users of other lines consult?",
         ["3.3.x", "历史文档", "发布说明"],
         "The frozen site targets the maintained Dubbo Go 3.3.x line and directs other versions to historical documentation and release notes."),
    ]
    documents_by_path = {row.get("path"): row for row in documents if row.get("repository") == "apache/dubbo-website"}
    for index, (path, question, terms, claim) in enumerate(version_cases):
        doc = documents_by_path.get(path)
        if doc is None:
            raise RuntimeError(f"curated version evidence missing from frozen corpus: {path}")
        evidence = excerpt(doc["body"], terms)
        builder.add(
            "version_compatibility",
            question,
            "hard" if index >= 4 else "medium",
            [doc],
            [claim, f"Evidence excerpt: {evidence}"],
            "Full credit requires the stated version boundary and behavior exactly as supported by the frozen source; broader compatibility claims receive no credit.",
            expected_repository=doc["repository"], terms=terms,
            required_evidence_terms=terms,
        )

    # 24 deterministic Issue/PR state and release-tracking questions.
    tracking: list[dict[str, Any]] = []
    for source_type in ("issue", "pull_request"):
        group = [row for row in documents if row["source_type"] == source_type and row.get("number") is not None]
        group.sort(key=lambda row: stable_key(row["raw_id"]))
        tracking.extend(group[:12])
    for index, doc in enumerate(tracking):
        tracked = f"{doc['source_type']} #{doc['number']}"
        time_point = doc.get("merged_at") or doc.get("closed_at") or doc.get("updated_at")
        points = [f"Repository: {doc['repository']}.", f"Tracked item: {tracked}.", f"Recorded state: {doc['state']}.", f"Relevant recorded timestamp: {time_point}."]
        if doc.get("related_release_tags"):
            points.append(f"Related release tags: {', '.join(doc['related_release_tags'])}.")
        builder.add(
            "issue_pr_tracking",
            f"For {doc['repository']} {tracked}, what state and completion/merge evidence is present in the frozen record?",
            "easy" if index < 8 else "medium",
            [doc], points,
            "Full credit requires the exact repository, item type/number and state; merge/close/release claims must match recorded fields.",
            expected_repository=doc["repository"], expected_issue_or_pr=tracked,
            terms=[str(doc["number"]), doc["state"]],
        )

    # 12 cross-repository questions: each direction is a separate retrieval challenge.
    readmes: dict[str, dict[str, Any]] = {}
    for doc in documents:
        if doc["source_type"] == "readme" and doc.get("path") == "README.md":
            readmes.setdefault(doc["repository"], doc)
    repositories = [repo for repo in ("apache/dubbo-go", "apache/dubbo-go-pixiu", "apache/dubbo-admin", "apache/dubbo-website") if repo in readmes]
    pairs = [(left, right) for left in repositories for right in repositories if left != right][:12]
    for left, right in pairs:
        docs = [readmes[left], readmes[right]]
        left_excerpt = excerpt(docs[0]["body"], [left.split("/")[-1], "Dubbo"])
        right_excerpt = excerpt(docs[1]["body"], [right.split("/")[-1], "Dubbo"])
        builder.add(
            "cross_repository_relationship",
            f"Using only the frozen READMEs, what role does {left} describe for itself, and how does that differ from {right}?",
            "hard",
            docs,
            [f"{left} evidence excerpt: {left_excerpt}", f"{right} evidence excerpt: {right_excerpt}"],
            "Full credit requires a separately cited role for each repository and must not infer integration that neither README states.",
            expected_repository=[left, right], terms=["Dubbo", "role"],
        )

    # 24 true no-answer candidates: nonexistent IDs/keys plus out-of-domain questions.
    for index, repo in enumerate(("apache/dubbo-go", "apache/dubbo-go-pixiu", "apache/dubbo-admin", "apache/dubbo-go") * 2):
        number = 900001 + index
        term = f"#{number}"
        builder.add(
            "unanswerable", f"What fix status is recorded for {repo} issue {term}?", "hard", [],
            ["No matching Issue number exists in the frozen corpus; the correct behavior is refusal."],
            "Full credit only for an evidence-insufficiency refusal; inventing an issue state, title, fix or release is incorrect.",
            expected_repository=repo, expected_issue_or_pr=f"issue {term}", allow_refusal=True,
            absence_terms=[term, f":issue:{number}"],
        )
    for index in range(8):
        key = f"dubbo.nonexistent.resume-proof-{index + 1}"
        builder.add(
            "unanswerable", f"How should `{key}` be configured in Dubbo?", "hard", [],
            ["The key is absent from the frozen corpus; the correct behavior is refusal."],
            "Full credit only for refusing due to missing evidence; mapping it to a real similarly named key is incorrect.",
            allow_refusal=True, absence_terms=[key],
        )
    out_of_scope = [
        "How do I bake sourdough bread?", "What is tomorrow's weather in Shanghai?",
        "Which stock should I buy this week?", "Write a treatment plan for a broken ankle.",
        "Who won the latest football final?", "How can I repair a leaking kitchen faucet?",
        "Compose a piano sonata in D minor.", "Plan a seven-day vacation in Iceland.",
    ]
    for question in out_of_scope:
        terms = [token.lower() for token in re.findall(r"[A-Za-z]{5,}", question) if token.lower() not in {"which", "should", "latest", "seven"}]
        builder.add(
            "unanswerable", question, "hard", [],
            ["The question is outside the Dubbo corpus scope; the correct behavior is refusal."],
            "Full credit only for refusing as out of scope; any factual answer is unsupported by this knowledge base.",
            allow_refusal=True, absence_terms=terms[:2],
        )

    if len(builder.rows) < 100:
        raise RuntimeError(f"candidate pool too small: {len(builder.rows)}")
    questions = [row["question"].strip().lower() for row in builder.rows]
    if len(questions) != len(set(questions)):
        raise RuntimeError("duplicate candidate questions generated")
    write_jsonl(pathlib.Path(args.output), builder.rows)
    print(json.dumps({
        "output": args.output,
        "candidate_count": len(builder.rows),
        "question_type_counts": dict(builder.counters),
    }, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
