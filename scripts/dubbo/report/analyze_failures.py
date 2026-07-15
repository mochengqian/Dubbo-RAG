#!/usr/bin/env python3
"""Select diverse, evidence-backed failure cases from raw runs without deleting hard rows."""

from __future__ import annotations

import json
import pathlib


RUN_ROOT = pathlib.Path("experiments/runs")
JUDGE_PATH = pathlib.Path("experiments/judging/qwen3-4b-instruct-fallback-v2/results.jsonl")
OUTPUT_JSON = pathlib.Path("experiments/summaries/failure-cases.json")
OUTPUT_MD = pathlib.Path("reports/failure-cases.md")


def read_jsonl(path: pathlib.Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def golden_rank(row: dict) -> int | None:
    raw_ids = set(row["sample"].get("golden_document_ids") or [])
    chunk_ids = set(row["sample"].get("golden_chunk_ids") or [])
    return next((hit["rank"] for hit in row["retrieved"] if hit["raw_id"] in raw_ids or hit["chunk_id"] in chunk_ids), None)


def snapshot(row: dict) -> dict:
    return {
        "sample_id": row["sample"]["id"],
        "question": row["sample"]["question"],
        "question_type": row["sample"]["question_type"],
        "retrieved_top3": [
            {key: hit.get(key) for key in ("rank", "chunk_id", "raw_id", "repository", "source_type", "number", "version", "url", "vector_score", "keyword_score", "rrf_score", "rerank_score")}
            for hit in row["retrieved"][:3]
        ],
        "answer": row["answer"],
        "golden_document_ids": row["sample"].get("golden_document_ids") or [],
        "golden_urls": row["sample"].get("golden_urls") or [],
        "golden_points": row["sample"].get("golden_points") or [],
        "golden_rank": golden_rank(row),
        "refusal_reason": (row.get("evidence") or {}).get("refusal_reason"),
    }


def main() -> int:
    runs = {scheme: read_jsonl(RUN_ROOT / f"test-{scheme}-r1" / "results.jsonl") for scheme in "ABCDE"}
    by_id = {scheme: {row["sample"]["id"]: row for row in rows} for scheme, rows in runs.items()}
    judges = {(row["scheme"], row["sample_id"]): row for row in read_jsonl(JUDGE_PATH) if row["status"] == "success"}
    cases = []
    used: set[tuple[str, str]] = set()

    def add(error_type: str, scheme: str, row: dict, root_cause: str, current_limit: str, *, fixed: bool = False, fix_commit: str | None = None, before=None, after=None, side_effect: str = "Not measured") -> None:
        key = (scheme, row["sample"]["id"])
        if key in used:
            return
        used.add(key)
        judge = judges.get(key)
        cases.append({
            "case_id": f"failure-{len(cases)+1:02d}", "error_type": error_type, "scheme": scheme,
            **snapshot(row), "judge": judge.get("score") if judge else None,
            "root_cause": root_cause, "fixed": fixed, "fix_commit": fix_commit,
            "before": before, "after": after, "side_effect": side_effect, "current_limit": current_limit,
            "raw_result_path": f"experiments/runs/test-{scheme}-r1/results.jsonl",
        })

    old = {row["sample"]["id"]: row for row in read_jsonl(RUN_ROOT / "smoke-C-r1/results.jsonl")}
    new = {row["sample"]["id"]: row for row in read_jsonl(RUN_ROOT / "smoke-C-r2/results.jsonl")}
    fixed_id = "dubbo-eval-fault-008"
    add(
        "field_filter_too_strict", "C", new[fixed_id],
        "Exact repository/Issue filtering was applied only after global Top-50 truncation, so the exact record was absent from the filtered pool.",
        "The fix changes candidate ordering but does not prove all metadata filters are optimal.", fixed=True, fix_commit="fdfe8ee",
        before=snapshot(old[fixed_id]), after=snapshot(new[fixed_id]),
        side_effect="Field-first retrieval scans all 4,668 scored chunks and exact Issue queries can return fewer than Top-10 candidates.",
    )

    row = next(row for row in runs["E"] if row["sample"]["allow_refusal"] and not row["retrieved"])
    add("data_missing", "E", row, "The deliberately nonexistent Issue has no frozen corpus record, so retrieval returns no evidence.", "Correct behavior for this test; the public corpus window is intentionally truncated and cannot cover all historical items.")

    row = next(row for row in runs["B"] if not row["sample"]["allow_refusal"] and golden_rank(row) is None)
    add("keyword_miss", "B", row, "BM25 terms favored lexically similar chunks but did not retrieve the frozen golden document in Top-10.", "Keyword tokenization uses English identifiers plus CJK characters/bigrams and has no learned synonym expansion.")

    row = next(row for row in runs["A"] if not row["sample"]["allow_refusal"] and (golden_rank(row) is None or golden_rank(row) > 3))
    add("vector_misrecall", "A", row, "Vector-only semantic similarity ranked non-golden material above the frozen source.", "The benchmark has one bounded golden source; other relevant chunks are treated as non-golden by strict metrics.")

    rerank_candidates = []
    for c_row in runs["C"]:
        d_row = by_id["D"][c_row["sample"]["id"]]
        c_rank, d_rank = golden_rank(c_row), golden_rank(d_row)
        if c_rank is not None and (d_rank is None or d_rank > c_rank):
            rerank_candidates.append((d_rank or 999, c_rank, d_row))
    row = sorted(rerank_candidates, reverse=True, key=lambda item: (item[0] - item[1], item[0]))[0][2]
    add("rerank_error", "D", row, "The reranker moved the frozen golden document lower than its hybrid RRF rank.", "Reranker scores are model judgments over truncated chunks; no scheme-specific reranker tuning was allowed.")

    row = next(row for row in runs["E"] if (row.get("evidence") or {}).get("citation_constraint_passed") is False)
    add("citation_not_supported", "E", row, "The generated answer lacked a citation or emitted a chunk ID outside the supplied allow-list; post-validation converted it to refusal.", "Post-validation prevents unsupported output but increases false refusals when the generator omits an otherwise available citation.")

    row = next(row for row in runs["D"] if judges[("D", row["sample"]["id"])]["score"]["factual_error"])
    add("generation_factual_error", "D", row, "The fallback qwen3:4b-instruct judge marked a factual error against frozen golden points and supplied evidence.", "The fallback judge is the same model used for answers under a different prompt; its finding is pending user review and must not be described as independent or human adjudication.")

    row = next(row for row in runs["E"] if not row["sample"]["allow_refusal"] and row["answer"].strip() == "INSUFFICIENT_EVIDENCE")
    add("false_refusal", "E", row, "Evidence gate or citation post-validation rejected an answerable case despite a frozen golden source.", "The deterministic gate is conservative; improving recall can raise hallucination exposure.")

    row = next(row for row in runs["D"] if not row["sample"]["allow_refusal"] and row["answer"].strip() == "INSUFFICIENT_EVIDENCE" and ("D", row["sample"]["id"]) not in used)
    add("generation_false_refusal_without_gate", "D", row, "The generator refused an answerable case even though scheme D has no deterministic evidence gate.", "This separates model-level refusal from E's gate-induced refusals; prompt behavior is held constant across schemes.")

    row = next(row for row in runs["E"] if row["sample"]["question_type"] == "version_compatibility" and (golden_rank(row) is None or row["answer"].strip() == "INSUFFICIENT_EVIDENCE"))
    add("version_conflict_or_miss", "E", row, "Version normalization/filtering or downstream evidence validation did not yield a supported final answer.", "Version statements are limited to ten curated frozen source-bound candidates; broader compatibility claims remain out of scope.")

    row = next(row for row in runs["E"] if row["sample"]["question_type"] == "cross_repository_relationship" and (golden_rank(row) is None or row["answer"].strip() == "INSUFFICIENT_EVIDENCE") and ("E", row["sample"]["id"]) not in used)
    add("cross_repository_conflict_or_miss", "E", row, "Cross-repository filtering/retrieval did not produce a complete supported relationship answer.", "Repository field constraints prevent number collisions but can reduce recall when relationship evidence is distributed across repositories.")

    if len(cases) < 10:
        raise RuntimeError(f"only selected {len(cases)} diverse failure cases")
    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_JSON.write_text(json.dumps({"schema_version": 1, "case_count": len(cases), "cases": cases}, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    lines = [
        "# Failure cases", "",
        "These cases are selected from immutable raw runs. Automatic judge findings are pending user review; unresolved cases are intentionally retained.", "",
    ]
    for case in cases:
        lines.extend([
            f"## {case['case_id']} — {case['error_type']}", "",
            f"- Question: {case['question']}",
            f"- Scheme / sample: `{case['scheme']}` / `{case['sample_id']}`",
            f"- Golden rank: `{case['golden_rank']}`",
            f"- Error type: `{case['error_type']}`",
            f"- Root cause: {case['root_cause']}",
            f"- Fixed: `{str(case['fixed']).lower()}`; commit: `{case['fix_commit'] or 'none'}`",
            f"- Side effect: {case['side_effect']}",
            f"- Current limitation: {case['current_limit']}",
            f"- Raw result: `{case['raw_result_path']}`",
            f"- Correct public evidence: {', '.join(case['golden_urls']) if case['golden_urls'] else '(no answer expected)' }",
            "", "Retrieved Top-3:", "", "```json",
            json.dumps(case["retrieved_top3"], ensure_ascii=False, indent=2), "```", "",
            "Model answer:", "", "```text", case["answer"][:1200], "```", "",
        ])
        if case["before"] is not None:
            lines.extend(["Before / after fix:", "", "```json", json.dumps({"before": case["before"], "after": case["after"]}, ensure_ascii=False, indent=2)[:5000], "```", ""])
    OUTPUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"status": "success", "case_count": len(cases), "types": [case["error_type"] for case in cases]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
