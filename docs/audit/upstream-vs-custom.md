# Upstream versus this branch

Baseline: `mochengqian/Dubbo-RAG@2c9c4734f3d452f754eb8121cff688baa578cbef`.

## Attribution rule

Only code and evidence added after the frozen baseline may be described as this project’s contribution. An upstream implementation remains upstream even when this branch configures, exercises, or evaluates it.

## Upstream capabilities that must not be claimed as new work

- Java/Spring Boot RAG application, SSE chat, authentication-facing controllers, PostgreSQL business schema and frontend.
- Document upload, MIME parser selection, structured/block-aware chunking, embedding invocation and PG/Milvus vector storage.
- Parallel vector/intent/keyword channels, deduplication, RRF fusion, optional rerank and query rewrite.
- LLM intent classifier, prompt templates, conversation memory and LLM-based memory summary.
- Model provider routing, in-JVM three-state circuit breaker, first-packet probing and candidate fallback.
- Redis fair queue/rate limit, HTTP/MQ idempotency, RocketMQ async processing and PostgreSQL RAG trace.
- MCP client/registry/tool execution and the sample MCP server.
- Retrieval-only `/rag/eval` endpoint.

## Confirmed gaps that define custom work

| Gap at baseline | Evidence | Planned branch contribution | Status |
|---|---|---|---|
| No Dubbo corpus pipeline or source manifest | no `datasets/` or Dubbo collector | raw-preserving official docs/GitHub collection, cleaning, dedup, chunking, statistics, hashes | Implemented in `4136c20`; generated corpus and hashes committed |
| No Dubbo metadata schema | `RetrievedChunk` has id/text/score only | repository/version/config/error/issue/PR/release/source metadata | Implemented and covered by focused tests; commit SHA is this change's Git history entry |
| Metadata dropped at retrieval boundary | PG/Milvus/ES retrievers return id/text/score only | persist and restore structured metadata through retrieval | Implemented for PG, Milvus and ES; runtime query validation follows after restart |
| No Dubbo query parser | generic term mapping + LLM rewrite only | deterministic repository/version/config/class/error/number/state parser | Implemented with 8 parser tests |
| No field filters/boosts | PG vector collection filter and ES collection filter only | exact-field matching, conflict-safe filters and boosts | Implemented in the main postprocessor chain; 19 focused tests and real issue-query smoke pass |
| No structured citations | context formatter concatenates text | used chunk IDs, source URLs and citation payload | Implemented in the answer main chain, SSE and `/rag/eval`; 31 focused tests and real SSE smoke pass |
| Refusal only on empty context | `handleEmptyRetrieval` | explicit evidence gate with source/score/support/conflict/out-of-scope reasons | Implemented before LLM invocation; real out-of-scope SSE returns `OUT_OF_SCOPE` |
| No frozen evaluation corpus | no evaluation dataset files | AI-built, cross-verified candidate set; frozen tune/test manifest and hash | Implemented as canonical v3: 103 frozen candidates, deterministic 31/72 split, checklist and reproducibility validation; pending user review |
| No A-E reproducible runner | `/rag/eval` has one hard-coded pipeline | independent configs, smoke/full runs, three repetitions, raw JSONL | Not implemented yet |
| No required metric/report pipeline | no report scripts/raw runs | deterministic retrieval metrics, answer/judge records, latency/cost summaries | Not implemented yet |

## Current contribution wording boundary

The branch may claim the committed data pipeline, query/metadata adaptation, fielded retrieval, structured citations, deterministic evidence gate and AI-built/cross-verified frozen candidate set only with their exact code, test and commit references. It must not call the set human-evaluated, and must not yet claim completed A-E experiments, answer-quality metrics or numeric improvements. The single allow/refuse SSE smoke establishes runtime behavior only and is not an effectiveness benchmark.

Each later contribution will require all of: code diff, focused tests, generated data or run records where applicable, an independent Git commit, and an entry in `reports/evidence-map.md`.
