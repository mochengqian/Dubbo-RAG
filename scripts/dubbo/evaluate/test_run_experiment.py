#!/usr/bin/env python3
from __future__ import annotations

import importlib.util
import pathlib
import unittest


RUNNER_PATH = pathlib.Path(__file__).with_name("run_experiment.py")
SPEC = importlib.util.spec_from_file_location("dubbo_experiment_runner", RUNNER_PATH)
RUNNER = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(RUNNER)


class QueryParserTest(unittest.TestCase):
    def test_pixiu_does_not_imply_dubbo_go(self) -> None:
        self.assertEqual(RUNNER.parse_query("dubbo-go-pixiu 怎么配置")["repositories"], ["apache/dubbo-go-pixiu"])

    def test_explicit_cross_repository_query(self) -> None:
        repositories = RUNNER.parse_query("dubbo-go 与 dubbo-go-pixiu 的关系")["repositories"]
        self.assertEqual(set(repositories), {"apache/dubbo-go", "apache/dubbo-go-pixiu"})

    def test_version_and_pr(self) -> None:
        parsed = RUNNER.parse_query("Dubbo 3.3.x PR 1234")
        self.assertEqual(parsed["versions"], ["3.3.x"])
        self.assertEqual((parsed["source_type"], parsed["number"]), ("pull_request", 1234))


class RetrievalAdaptationTest(unittest.TestCase):
    def test_full_field_adaptation_recovers_exact_item_outside_global_top_k(self) -> None:
        chunks = [
            {"chunk_id": "wrong", "repository": "apache/dubbo-admin", "source_type": "issue", "number": 8, "content": "high score"},
            {"chunk_id": "exact", "repository": "apache/dubbo-go", "source_type": "issue", "number": 7, "content": "low score"},
        ]
        query = {"repositories": ["apache/dubbo-go"], "number": 7, "source_type": "issue", "config_keys": [], "versions": []}
        rows = RUNNER.field_adapt_full(chunks, RUNNER.np.asarray([0.99, 0.01]), query, "vector_score", 1)
        self.assertEqual(rows[0]["chunk"]["chunk_id"], "exact")

    def test_rrf_preserves_max_field_boost(self) -> None:
        chunk = {"chunk_id": "c1"}
        merged = RUNNER.rrf(
            [{"chunk": chunk, "vector_score": 1.2, "field_boost": 0.3}],
            [{"chunk": chunk, "keyword_score": 2.0, "field_boost": 1.5}],
            60,
        )
        self.assertEqual(merged[0]["field_boost"], 1.5)

    def test_evidence_gate_rejects_cross_repository_number_ambiguity(self) -> None:
        query = {"domain_scope": True, "repositories": [], "number": 7, "source_type": "issue", "config_keys": [], "versions": []}
        candidates = []
        for repository in ("apache/dubbo-go", "apache/dubbo-admin"):
            chunk = {
                "chunk_id": repository, "raw_id": repository, "source_type": "issue", "repository": repository,
                "number": 7, "title": "issue", "url": "https://example.invalid", "collected_at": "2026-01-01T00:00:00Z",
                "content": "Dubbo issue seven technical evidence",
            }
            candidates.append({"chunk": chunk})
        result = RUNNER.evidence_gate("Dubbo issue 7", candidates, query)
        self.assertFalse(result["allowed"])
        self.assertEqual(result["reason"], "NUMBER_REPOSITORY_AMBIGUITY")


if __name__ == "__main__":
    unittest.main()
