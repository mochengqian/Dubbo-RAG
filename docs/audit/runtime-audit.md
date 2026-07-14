# Runtime audit

Collected at 2026-07-14 on the local machine. Raw output is `evidence/environment/environment-audit.txt`.

| Item | Observed fact | Impact |
|---|---|---|
| OS | macOS 26.5.1, arm64 | Docker images and native tools must support arm64 |
| CPU/GPU | Apple M5, 10 CPU cores, 8 GPU cores | local CPU/Metal possible; no CUDA |
| Memory | 16 GiB | avoid enabling all middleware and large local models at once |
| Disk | 276 GiB available | sufficient for bounded corpus and containers |
| Java | Initial Homebrew OpenJDK 25.0.2; installed OpenJDK 17.0.19 at `/opt/homebrew/opt/openjdk@17` | JDK 25 compilation did not run Lombok processing; JDK 17 package succeeds |
| Maven | 3.9.14 | available |
| Docker | CLI/server 29.3.1, Compose 5.1.1 | Docker Desktop was started; three minimal services are healthy |
| Node/npm | 25.8.1 / 11.16.0 | available, but newer than typical frontend support range |
| Python | 3.9.6 | available for corpus/evaluation scripts |
| Ollama | installed 0.32.0; endpoint `http://127.0.0.1:11434` | exact local chat/embedding artifacts are downloaded separately and recorded in model manifests |
| Model credentials | no common provider environment-variable names detected | remote model calls currently blocked; no secret values were read or logged |
| GitHub network | API reachable; anonymous core quota 60/60 at audit | bounded unauthenticated collection is possible; full issue/PR collection needs careful caching/windowing |
| GitHub web | direct homepage probe timed out once | Git/API clone still succeeded; preserve network failures |

## Verified minimal services

| Service | Exact image/version | Host port | Health evidence |
|---|---|---:|---|
| PostgreSQL + pgvector | `pgvector/pgvector:0.8.1-pg16` wrapped by `infra/postgres.Dockerfile` | 5432 | healthy; pgvector `0.8.1`; 22 public tables |
| Redis | `redis:7.4.2-alpine` | 6379 | healthy; authenticated `PONG` |
| S3-compatible storage | `minio/minio:RELEASE.2025-04-22T22-12-26Z` | 9000/9001 | healthy; both application buckets created |
| Backend | Spring Boot 3.5.7 on OpenJDK 17.0.19 | 9090, context `/api/ragent` | measured starts in 5.25–5.395 seconds; login and protected settings API succeeded |
| Local model service | Ollama 0.32.0 | 11434 | `/api/version` succeeded; exact artifacts listed below |

## Verified local models

| Role | Provider / endpoint | Model ID | Local artifact ID | Verified behavior |
|---|---|---|---|---|
| Chat | Ollama OpenAI-compatible, `http://127.0.0.1:11434/v1/chat/completions` | `qwen3:4b-instruct` | `0edcdef34593` | exact `OLLAMA_OK` response in 0.866 seconds; 15 prompt + 4 completion tokens |
| Embedding | Ollama OpenAI-compatible, `http://127.0.0.1:11434/v1/embeddings` | `qwen3-embedding:0.6b` | `ac6da0dfba84` | requested and returned 1024 dimensions |
| Rerank | upstream local no-op provider | `noop` | not applicable | configured but disabled for the minimal runtime |

`qwen3:4b` (`359d7dd4bcda`) was also tested and retained as a failed runtime candidate: it spent most completion tokens on reasoning even when the OpenAI-compatible request asked for thinking to be disabled. It is not the selected local chat model.

## End-to-end smoke evidence

The successful run created knowledge base `2077097109873496064`, document `2077097110666219520`, and chunk `2077097111605743616`. PostgreSQL confirms that chunk has a 1024-dimensional embedding in collection `dubbo_runtime_smoke_20260714182516`. The RAG request returned SSE `meta`, streamed `message` events, `finish`, and `[DONE]`; conversation `2077097118828335104` persisted with an 18-character title.

The application trace ID is `2077097118966747136`: status `SUCCESS`, total duration 11,106 ms, title generation 747 ms, intent resolution 2,852 ms, retrieval 140 ms, and LLM first packet wait 5,992 ms. These are one smoke observation, not benchmark statistics. Raw request/response, backend logs, PostgreSQL queries, and exact command timings are under `evidence/logs/` and indexed by `evidence/commands/execution.log`.

The default application also declares RocketMQ, optional Elasticsearch and optional MCP. A real first start without RocketMQ reached Redis, MinIO and PostgreSQL, then failed while starting three message-listener containers. The added `rag.async.enabled` condition defaults to `true` to preserve upstream behavior; `application-local.yaml` sets it to `false` for the minimal runtime. MCP is disabled by an empty server list and keyword retrieval remains `none`. RocketMQ is therefore proven necessary for the upstream asynchronous UI chunking path, but not for manual chunk creation or synchronous evaluation.

## Reproduced failures

1. Maven Central interrupted `groovy-3.0.9.jar` after 7,739,712 of 8,004,986 bytes; retry succeeded.
2. JDK 25 compilation produced missing Lombok-generated members; JDK 17 package succeeded.
3. Redis health command originally single-quoted its password variable; the shell did not expand it. The double-quoted command is healthy.
4. Runtime bind mounts for PostgreSQL init SQL blocked Docker Desktop container start. A tiny derived image now copies the unchanged upstream SQL at build time.
5. Backend without RocketMQ failed at `RocketMQMessageListenerBeanPostProcessor`; the local conditional toggle resolved the minimal-start case.
6. The first model-backed RAG request timed out at 180 seconds. Trace `2077092992090374144` shows title generation took 219,083 ms and PostgreSQL then rejected a title longer than `varchar(128)`. The upstream implementation only put `title-max-length` in the prompt. A deterministic Unicode-aware clamp now enforces both the configured limit and database limit; four focused tests pass. The non-thinking instruct model and this guard produced the successful run above.
