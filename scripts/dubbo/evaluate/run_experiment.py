#!/usr/bin/env python3
"""Run one immutable A-E experiment configuration and preserve raw per-question records."""

from __future__ import annotations

import argparse
import collections
import datetime as dt
import hashlib
import json
import math
import pathlib
import platform
import re
import subprocess
import time
import urllib.error
import urllib.request
from typing import Any

import numpy as np


WORD_RE = re.compile(r"[a-z0-9]+(?:[._:/#-][a-z0-9]+)*", re.I)
CJK_RE = re.compile(r"[\u3400-\u9fff]+")
CONFIG_RE = re.compile(r"\b(?:dubbo(?:\.[a-z0-9_-]+){2,}|DUBBO(?:_[A-Z0-9]+){2,})\b", re.I)
VERSION_RE = re.compile(r"(?<![\w.])v?(\d+\.\d+(?:\.\d+)?(?:[-._][0-9A-Za-z.-]+)?|\d+\.\d+\.x)(?![\w.])", re.I)
NUMBER_RE = re.compile(r"(?i)\b(issue|pull_request|pull request|pr)\s*#?(\d+)\b")
CITATION_RE = re.compile(r"\[([A-Za-z0-9._:-]+)]")
STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "does", "for", "from", "how", "i", "in", "is",
    "it", "of", "on", "or", "should", "the", "this", "to", "using", "versus", "what", "when", "where",
    "which", "with", "according", "documented", "frozen", "material", "evidence", "present", "recorded",
    "dubbo", "apache", "source", "item", "users", "page", "look", "up", "only",
}


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def read_jsonl(path: pathlib.Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def sha256(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def text_sha256(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def stable_key(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def tokenize(text: str) -> list[str]:
    lowered = text.casefold()
    tokens = [token.strip("._:/#-") for token in WORD_RE.findall(lowered)]
    for segment in CJK_RE.findall(lowered):
        tokens.extend(segment)
        tokens.extend(segment[index:index + 2] for index in range(len(segment) - 1))
    return [token for token in tokens if token]


def http_json(endpoint: str, payload: dict[str, Any], timeout: int) -> dict[str, Any]:
    request = urllib.request.Request(
        endpoint,
        data=json.dumps(payload, ensure_ascii=False).encode(),
        headers={"Content-Type": "application/json", "User-Agent": "dubbo-rag-experiment/1"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        detail = error.read().decode(errors="replace")
        raise RuntimeError(f"HTTP {error.code} from {endpoint}: {detail[:2000]}") from error


class BM25Index:
    def __init__(self, documents: list[str], k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self.term_frequencies = [collections.Counter(tokenize(text)) for text in documents]
        self.lengths = np.asarray([sum(counter.values()) for counter in self.term_frequencies], dtype=np.float32)
        self.average_length = float(np.mean(self.lengths)) if len(self.lengths) else 1.0
        document_frequency: collections.Counter[str] = collections.Counter()
        for counter in self.term_frequencies:
            document_frequency.update(counter.keys())
        count = len(documents)
        self.idf = {term: math.log(1 + (count - freq + 0.5) / (freq + 0.5)) for term, freq in document_frequency.items()}

    def scores(self, query: str) -> np.ndarray:
        result = np.zeros(len(self.term_frequencies), dtype=np.float32)
        query_terms = collections.Counter(tokenize(query))
        for term, query_count in query_terms.items():
            idf = self.idf.get(term)
            if idf is None:
                continue
            for index, frequencies in enumerate(self.term_frequencies):
                frequency = frequencies.get(term, 0)
                if not frequency:
                    continue
                denominator = frequency + self.k1 * (1 - self.b + self.b * self.lengths[index] / self.average_length)
                result[index] += query_count * idf * (frequency * (self.k1 + 1) / denominator)
        return result


def top_indices(scores: np.ndarray, limit: int) -> list[int]:
    if not len(scores) or limit <= 0:
        return []
    limit = min(limit, len(scores))
    selected = np.argpartition(-scores, limit - 1)[:limit]
    return sorted((int(index) for index in selected), key=lambda index: (-float(scores[index]), index))


def parse_query(question: str) -> dict[str, Any]:
    lowered = question.casefold()
    repositories = []
    pixiu_aliases = ("apache/dubbo-go-pixiu", "dubbo-go-pixiu", "pixiu")
    if any(value in lowered for value in pixiu_aliases):
        repositories.append("apache/dubbo-go-pixiu")
    if "apache/dubbo-admin" in lowered or "dubbo-admin" in lowered:
        repositories.append("apache/dubbo-admin")
    if "apache/dubbo-website" in lowered or "dubbo-website" in lowered:
        repositories.append("apache/dubbo-website")
    # Remove the compound repository name before matching dubbo-go. Otherwise a
    # Pixiu-only question is incorrectly treated as a cross-repository query.
    without_pixiu = lowered.replace("apache/dubbo-go-pixiu", "").replace("dubbo-go-pixiu", "")
    if "apache/dubbo-go" in without_pixiu or "dubbo-go" in without_pixiu:
        repositories.append("apache/dubbo-go")
    number_match = NUMBER_RE.search(question)
    tracked_type = None
    number = None
    if number_match:
        tracked_type = "pull_request" if number_match.group(1).casefold() in {"pr", "pull request", "pull_request"} else "issue"
        number = int(number_match.group(2))
    return {
        "repositories": repositories,
        "source_type": tracked_type,
        "number": number,
        "config_keys": sorted(set(CONFIG_RE.findall(question))),
        "versions": sorted(set(match.group(1).lstrip("vV") for match in VERSION_RE.finditer(question))),
        "domain_scope": bool("dubbo" in lowered or repositories or CONFIG_RE.search(question) or number_match),
    }


def field_match_score(chunk: dict[str, Any], query: dict[str, Any]) -> float:
    score = 0.0
    if query["repositories"] and chunk.get("repository") in query["repositories"]:
        score += 0.30
    if query["number"] is not None and chunk.get("number") == query["number"]:
        score += 3.0
    content = chunk.get("content", "").casefold()
    metadata_configs = {str(value).casefold() for value in chunk.get("config_keys") or []}
    for key in query["config_keys"]:
        if key.casefold() in metadata_configs or key.casefold() in content:
            score += 1.50
    metadata_versions = {str(value).casefold().lstrip("v") for value in ([chunk.get("version")] + (chunk.get("related_release_tags") or [])) if value}
    for version in query["versions"]:
        if version.casefold() in metadata_versions or version.casefold() in content:
            score += 0.75
    return score


def field_adapt(candidates: list[dict[str, Any]], query: dict[str, Any], score_field: str) -> list[dict[str, Any]]:
    filtered = []
    for candidate in candidates:
        chunk = candidate["chunk"]
        if query["repositories"] and chunk.get("repository") not in query["repositories"]:
            continue
        if query["number"] is not None and chunk.get("number") != query["number"]:
            continue
        if query["source_type"] and chunk.get("source_type") != query["source_type"]:
            continue
        updated = dict(candidate)
        updated["field_boost"] = field_match_score(chunk, query)
        updated[score_field] = float(updated[score_field]) + updated["field_boost"]
        filtered.append(updated)
    return sorted(filtered, key=lambda row: (-float(row[score_field]), row["chunk"]["chunk_id"]))


def field_adapt_full(
    chunks: list[dict[str, Any]], scores: np.ndarray, query: dict[str, Any], score_field: str, limit: int,
) -> list[dict[str, Any]]:
    """Filter and boost before candidate truncation so exact records cannot be lost."""
    candidates = [{"chunk": chunk, score_field: float(scores[index])} for index, chunk in enumerate(chunks)]
    return field_adapt(candidates, query, score_field)[:limit]


def rrf(vector: list[dict[str, Any]], keyword: list[dict[str, Any]], rrf_k: int) -> list[dict[str, Any]]:
    combined: dict[str, dict[str, Any]] = {}
    for channel, rows in (("vector", vector), ("keyword", keyword)):
        for rank, row in enumerate(rows, start=1):
            chunk_id = row["chunk"]["chunk_id"]
            target = combined.setdefault(chunk_id, {"chunk": row["chunk"], "rrf_score": 0.0, "channel_ranks": {}, "vector_score": None, "keyword_score": None, "field_boost": 0.0})
            target["rrf_score"] += 1.0 / (rrf_k + rank)
            target["field_boost"] = max(float(target["field_boost"]), float(row.get("field_boost") or 0.0))
            target["channel_ranks"][channel] = rank
            if channel == "vector":
                target["vector_score"] = row.get("vector_score")
            else:
                target["keyword_score"] = row.get("keyword_score")
    return sorted(combined.values(), key=lambda row: (-row["rrf_score"], row["chunk"]["chunk_id"]))


def rerank(endpoint: str, model: str, question: str, candidates: list[dict[str, Any]], timeout: int, chunk_chars: int) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    documents = [
        f"repository={row['chunk'].get('repository')} source_type={row['chunk'].get('source_type')} number={row['chunk'].get('number')} title={row['chunk'].get('title')}\n{str(row['chunk'].get('content', ''))[:chunk_chars]}"
        for row in candidates
    ]
    result = http_json(endpoint, {"model": model, "query": question, "documents": documents}, timeout)
    reranked = []
    for hit in result.get("results") or []:
        index = int(hit["index"])
        updated = dict(candidates[index])
        updated["rerank_score"] = float(hit["relevance_score"])
        reranked.append(updated)
    if len(reranked) != len(candidates):
        raise RuntimeError(f"rerank result count mismatch: {len(reranked)} != {len(candidates)}")
    return reranked, result.get("usage") or {}


def evidence_gate(question: str, candidates: list[dict[str, Any]], query: dict[str, Any]) -> dict[str, Any]:
    trace = {"parsed_query": query, "candidate_count": len(candidates)}
    if not query["domain_scope"]:
        return {"allowed": False, "reason": "OUT_OF_SCOPE", "used": [], "trace": trace}
    if not candidates:
        return {"allowed": False, "reason": "NO_EVIDENCE", "used": [], "trace": trace}
    chunks = [row["chunk"] for row in candidates]
    required_metadata = ("chunk_id", "raw_id", "source_type", "repository", "title", "url", "collected_at")
    if any(not chunk.get(field) for chunk in chunks for field in required_metadata):
        return {"allowed": False, "reason": "MISSING_CITATION_METADATA", "used": [], "trace": trace}
    if query["repositories"] and not set(query["repositories"]) <= {chunk.get("repository") for chunk in chunks}:
        return {"allowed": False, "reason": "REPOSITORY_CONFLICT", "used": [], "trace": trace}
    if query["number"] is not None and not any(chunk.get("number") == query["number"] and chunk.get("source_type") == query["source_type"] for chunk in chunks):
        return {"allowed": False, "reason": "NUMBER_CONFLICT", "used": [], "trace": trace}
    matched_number_repositories = {
        chunk.get("repository") for chunk in chunks
        if query["number"] is not None and chunk.get("number") == query["number"] and chunk.get("source_type") == query["source_type"]
    }
    if query["number"] is not None and not query["repositories"] and len(matched_number_repositories) > 1:
        trace["matched_number_repositories"] = sorted(matched_number_repositories)
        return {"allowed": False, "reason": "NUMBER_REPOSITORY_AMBIGUITY", "used": [], "trace": trace}
    joined = "\n".join(json.dumps(chunk, ensure_ascii=False, sort_keys=True) for chunk in chunks).casefold()
    for key in query["config_keys"]:
        if key.casefold() not in joined:
            return {"allowed": False, "reason": "UNSUPPORTED_CONFIG_KEY", "used": [], "trace": trace}
    meaningful = [token for token in tokenize(question) if token not in STOPWORDS and len(token) > 1]
    coverage = (sum(token in joined for token in set(meaningful)) / len(set(meaningful))) if meaningful else 0.0
    trace["lexical_coverage"] = coverage
    if coverage < 0.08:
        return {"allowed": False, "reason": "LOW_RELEVANCE", "used": [], "trace": trace}
    used = candidates[:5]
    return {"allowed": True, "reason": None, "used": used, "trace": trace}


def format_evidence(candidates: list[dict[str, Any]], chunk_chars: int) -> str:
    if not candidates:
        return "(none)"
    blocks = []
    for row in candidates[:5]:
        chunk = row["chunk"]
        metadata = (
            f"chunk_id={chunk.get('chunk_id')} raw_id={chunk.get('raw_id')} repository={chunk.get('repository')} "
            f"source_type={chunk.get('source_type')} number={chunk.get('number')} version={chunk.get('version')} "
            f"state={chunk.get('state')} title={chunk.get('title')} url={chunk.get('url')}"
        )
        blocks.append(metadata + "\n" + str(chunk.get("content") or "")[:chunk_chars])
    return "\n\n---\n\n".join(blocks)


def stream_answer(config: dict[str, Any], prompt: str) -> dict[str, Any]:
    answer_config = config["answer"]
    payload = {
        "model": answer_config["model"],
        "messages": [{"role": "user", "content": prompt}],
        "stream": True,
        "think": False,
        "options": {
            "temperature": answer_config["temperature"], "seed": answer_config["seed"],
            "num_predict": answer_config["max_tokens"], "num_ctx": answer_config["context_tokens"],
        },
    }
    request = urllib.request.Request(answer_config["endpoint"], data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    started = time.perf_counter()
    first_packet_ms = None
    parts = []
    event_count = 0
    final_event: dict[str, Any] = {}
    with urllib.request.urlopen(request, timeout=config["timeout_seconds"]) as response:
        for raw_line in response:
            if not raw_line.strip():
                continue
            event = json.loads(raw_line)
            event_count += 1
            content = str((event.get("message") or {}).get("content") or "")
            if content and first_packet_ms is None:
                first_packet_ms = (time.perf_counter() - started) * 1000
            parts.append(content)
            if event.get("done"):
                final_event = event
    total_ms = (time.perf_counter() - started) * 1000
    return {
        "content": "".join(parts).strip(), "ttft_ms": round(first_packet_ms, 3) if first_packet_ms is not None else None,
        "total_ms": round(total_ms, 3), "stream_event_count": event_count, "raw_final_event": final_event,
        "input_tokens": final_event.get("prompt_eval_count"), "output_tokens": final_event.get("eval_count"),
    }


def serialize_candidate(row: dict[str, Any], rank: int) -> dict[str, Any]:
    chunk = row["chunk"]
    return {
        "rank": rank, "chunk_id": chunk.get("chunk_id"), "raw_id": chunk.get("raw_id"),
        "repository": chunk.get("repository"), "source_type": chunk.get("source_type"), "number": chunk.get("number"),
        "version": chunk.get("version"), "state": chunk.get("state"), "title": chunk.get("title"), "url": chunk.get("url"),
        "collected_at": chunk.get("collected_at"), "content": chunk.get("content"),
        "vector_score": row.get("vector_score"), "keyword_score": row.get("keyword_score"),
        "rrf_score": row.get("rrf_score"), "rerank_score": row.get("rerank_score"),
        "field_boost": row.get("field_boost"), "channel_ranks": row.get("channel_ranks"),
    }


def select_evaluation(rows: list[dict[str, Any]], limit: int | None) -> list[dict[str, Any]]:
    if limit is None or limit >= len(rows):
        return rows
    groups: dict[str, collections.deque] = {}
    for row in sorted(rows, key=lambda item: stable_key("smoke-v1:" + item["id"])):
        groups.setdefault(row["question_type"], collections.deque()).append(row)
    selected = []
    keys = sorted(groups)
    while len(selected) < limit and keys:
        remaining = []
        for key in keys:
            if len(selected) < limit and groups[key]:
                selected.append(groups[key].popleft())
            if groups[key]:
                remaining.append(key)
        keys = remaining
    return selected


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--retrieval-only", action="store_true")
    parser.add_argument("--output-root", default="experiments/runs")
    args = parser.parse_args()

    config_path = pathlib.Path(args.config)
    config = json.loads(config_path.read_text(encoding="utf-8"))
    if config["query_rewrite_enabled"]:
        raise RuntimeError("this controlled protocol requires query rewrite disabled for every scheme")
    output_dir = pathlib.Path(args.output_root) / args.run_id
    if output_dir.exists():
        raise RuntimeError(f"run directory already exists: {output_dir}")
    output_dir.mkdir(parents=True)
    result_path = output_dir / "results.jsonl"
    manifest_path = output_dir / "manifest.json"
    corpus_path = pathlib.Path(config["corpus"])
    evaluation_path = pathlib.Path(config["evaluation"])
    index_path = pathlib.Path(config["index"])
    prompt_template = pathlib.Path(config["prompt"]).read_text(encoding="utf-8")
    started_wall = utc_now()
    started = time.perf_counter()
    git_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    manifest: dict[str, Any] = {
        "schema_version": 1, "run_id": args.run_id, "status": "running", "started_at": started_wall,
        "scheme": config["scheme"], "config_path": str(config_path), "config_sha256": sha256(config_path),
        "config": config, "corpus_sha256": sha256(corpus_path), "evaluation_sha256": sha256(evaluation_path),
        "index_sha256": sha256(index_path), "prompt_sha256": text_sha256(prompt_template),
        "git_sha": git_sha, "python": platform.python_version(), "platform": platform.platform(),
        "concurrency": config["concurrency"], "retrieval_only": args.retrieval_only, "limit": args.limit,
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    chunks = read_jsonl(corpus_path)
    evaluation = select_evaluation(read_jsonl(evaluation_path), args.limit)
    with np.load(index_path, allow_pickle=False) as index_file:
        embeddings = np.asarray(index_file["embeddings"], dtype=np.float32)
    if embeddings.shape != (len(chunks), config["embedding"]["dimension"]):
        raise RuntimeError(f"index/corpus shape mismatch: {embeddings.shape} vs {len(chunks)}")
    bm25 = BM25Index([str(chunk.get("content") or "") for chunk in chunks])
    failures = 0

    with result_path.open("w", encoding="utf-8") as output:
        for sequence, sample in enumerate(evaluation, start=1):
            record_started = time.perf_counter()
            stage_ms: dict[str, float | None] = {name: None for name in ("query_embedding", "vector", "keyword", "fielded", "fusion", "rerank", "retrieval_total")}
            try:
                question = sample["question"]
                query = parse_query(question)
                retrieval_started = time.perf_counter()
                vector_rows: list[dict[str, Any]] = []
                keyword_rows: list[dict[str, Any]] = []
                vector_scores: np.ndarray | None = None
                keyword_scores: np.ndarray | None = None
                if config["vector_enabled"]:
                    embed_started = time.perf_counter()
                    embedding_result = http_json(config["embedding"]["endpoint"], {
                        "model": config["embedding"]["model"],
                        "input": config["embedding"]["query_instruction"] + question,
                        "dimensions": config["embedding"]["dimension"],
                    }, config["timeout_seconds"])
                    query_vector = np.asarray(embedding_result["data"][0]["embedding"], dtype=np.float32)
                    query_vector /= np.linalg.norm(query_vector)
                    stage_ms["query_embedding"] = round((time.perf_counter() - embed_started) * 1000, 3)
                    vector_started = time.perf_counter()
                    vector_scores = embeddings @ query_vector
                    if not config["fielded_retrieval_enabled"]:
                        vector_rows = [{"chunk": chunks[index], "vector_score": float(vector_scores[index])} for index in top_indices(vector_scores, config["vector_candidate_limit"])]
                    stage_ms["vector"] = round((time.perf_counter() - vector_started) * 1000, 3)
                if config["keyword_enabled"]:
                    keyword_started = time.perf_counter()
                    keyword_scores = bm25.scores(question)
                    if not config["fielded_retrieval_enabled"]:
                        keyword_rows = [{"chunk": chunks[index], "keyword_score": float(keyword_scores[index])} for index in top_indices(keyword_scores, config["keyword_candidate_limit"])]
                    stage_ms["keyword"] = round((time.perf_counter() - keyword_started) * 1000, 3)
                if config["fielded_retrieval_enabled"]:
                    field_started = time.perf_counter()
                    if vector_scores is not None:
                        vector_rows = field_adapt_full(chunks, vector_scores, query, "vector_score", config["vector_candidate_limit"])
                    if keyword_scores is not None:
                        keyword_rows = field_adapt_full(chunks, keyword_scores, query, "keyword_score", config["keyword_candidate_limit"])
                    stage_ms["fielded"] = round((time.perf_counter() - field_started) * 1000, 3)
                if config["fusion_enabled"]:
                    fusion_started = time.perf_counter()
                    candidates = rrf(vector_rows, keyword_rows, config["rrf_k"])
                    stage_ms["fusion"] = round((time.perf_counter() - fusion_started) * 1000, 3)
                else:
                    candidates = vector_rows if config["vector_enabled"] else keyword_rows
                rerank_usage: dict[str, Any] = {}
                if config["rerank_enabled"] and candidates:
                    rerank_started = time.perf_counter()
                    candidates, rerank_usage = rerank(
                        config["rerank"]["endpoint"], config["rerank"]["model"], question,
                        candidates[:config["rerank_candidate_limit"]], config["timeout_seconds"], config["rerank_chunk_chars"],
                    )
                    stage_ms["rerank"] = round((time.perf_counter() - rerank_started) * 1000, 3)
                candidates = candidates[:config["top_k"]]
                stage_ms["retrieval_total"] = round((time.perf_counter() - retrieval_started) * 1000, 3)

                gate = {"allowed": True, "reason": None, "used": candidates[:5], "trace": {"disabled": True}}
                if config["evidence_gate_enabled"]:
                    gate = evidence_gate(question, candidates, query)
                available_prompt_candidates = gate["used"] if config["evidence_gate_enabled"] else candidates
                prompt_candidates = available_prompt_candidates[:config["prompt_evidence_limit"]]
                prompt = prompt_template.format(question=question, evidence=format_evidence(prompt_candidates, config["prompt_chunk_chars"]))
                answer_result = None
                answer = ""
                refusal_reason = gate["reason"]
                if not gate["allowed"]:
                    answer = "INSUFFICIENT_EVIDENCE"
                elif not args.retrieval_only:
                    answer_result = stream_answer(config, prompt)
                    answer = answer_result["content"]
                raw_answer = answer
                citations = CITATION_RE.findall(answer)
                allowed_ids = {row["chunk"]["chunk_id"] for row in prompt_candidates}
                citation_constraint_passed = None
                if config["citation_constraint_enabled"] and gate["allowed"] and not args.retrieval_only:
                    citation_constraint_passed = bool(citations) and set(citations) <= allowed_ids
                    if not citation_constraint_passed:
                        refusal_reason = "CITATION_VALIDATION_FAILED"
                        answer = "INSUFFICIENT_EVIDENCE"
                        citations = []
                record = {
                    "schema_version": 1, "run_id": args.run_id, "sequence": sequence, "scheme": config["scheme"],
                    "sample": sample, "parsed_query": query, "retrieved": [serialize_candidate(row, rank) for rank, row in enumerate(candidates, start=1)],
                    "stage_latency_ms": stage_ms, "rerank_usage": rerank_usage,
                    "evidence": {
                        "allowed": gate["allowed"], "used_chunk_ids": [row["chunk"]["chunk_id"] for row in prompt_candidates],
                        "citation_urls": [row["chunk"].get("url") for row in prompt_candidates],
                        "refusal_reason": refusal_reason, "retrieval_trace": gate["trace"],
                        "citation_constraint_passed": citation_constraint_passed,
                    },
                    "answer": answer, "pre_constraint_answer": raw_answer, "answer_citations": citations,
                    "answer_model": answer_result, "answer_prompt_sha256": text_sha256(prompt),
                    "billed_cost_usd": 0.0, "cost_note": "local Ollama/llama.cpp; no billed API cost; electricity not estimated",
                    "status": "success", "error": None,
                    "record_total_ms": round((time.perf_counter() - record_started) * 1000, 3),
                }
            except Exception as error:
                failures += 1
                record = {
                    "schema_version": 1, "run_id": args.run_id, "sequence": sequence, "scheme": config["scheme"],
                    "sample": sample, "status": "failed", "error": f"{type(error).__name__}: {error}",
                    "stage_latency_ms": stage_ms, "record_total_ms": round((time.perf_counter() - record_started) * 1000, 3),
                }
            output.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
            output.flush()
            print(json.dumps({"run_id": args.run_id, "completed": sequence, "total": len(evaluation), "status": record["status"]}))

    manifest.update({
        "status": "success" if failures == 0 else "completed_with_failures", "completed_at": utc_now(),
        "elapsed_ms": round((time.perf_counter() - started) * 1000, 3), "sample_count": len(evaluation),
        "success_count": len(evaluation) - failures, "failure_count": failures,
        "results": str(result_path), "results_sha256": sha256(result_path), "results_bytes": result_path.stat().st_size,
    })
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, sort_keys=True))
    return 0 if failures == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
