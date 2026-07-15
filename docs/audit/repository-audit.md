# Repository fact audit

## Audit baseline and method

- Upstream: `https://github.com/mochengqian/Dubbo-RAG`
- Upstream branch: `main`
- Frozen commit: `2c9c4734f3d452f754eb8121cff688baa578cbef`
- Audit date: 2026-07-14
- Method: read concrete method bodies, follow callers/callees, inspect conditional registration and tests. README statements are not treated as implementation proof.
- Machine-readable mirror: `evidence/code-capabilities.json`

The repository retains the upstream ragent codebase with four Maven modules (`bootstrap`, `framework`, `infra-ai`, `mcp-server`) and a Vite/React frontend. The main backend requires Java 17 at compile target and exposes port 9090 with the compatibility context path `/api/ragent` by default.

## Real chat call chain

`RAGChatController.chat` → `RAGChatServiceImpl.streamChat` → `ChatQueueLimiter.enqueue` → `StreamChatTraceRunner.run` → `StreamChatPipeline.execute` → memory load/append → query rewrite/split → intent resolve → optional guidance/system-only short circuit → `RetrievalEngine.retrieve` → `MultiChannelRetrievalEngine.retrieveKnowledgeChannels` → channel searches → deduplication → RRF fusion → rerank → context formatting → `RAGPromptService.buildStructuredMessages` → `RoutingLLMService.streamChat` → `StreamChatEventHandler` SSE/persistence.

This chain is real application code. A class name or README diagram alone was not used to mark any capability as implemented.

## Real ingestion call chains

The knowledge UI path is asynchronous:

`KnowledgeDocumentController.upload` → metadata + object storage → `startChunk` → RocketMQ transaction message → `KnowledgeDocumentChunkConsumer.onMessage` → parser → structured chunking → embedding → PostgreSQL knowledge chunk + vector store.

There is also a synchronous pipeline API:

`IngestionTaskController` → `IngestionTaskServiceImpl.execute/upload` → database pipeline definition → `IngestionEngine.execute` → fetcher/parser/chunker/enhancer/enricher/indexer nodes. This is a real path, not merely an interface, but it still requires database state and the selected model/vector dependencies.

## Capability matrix

| Capability | File / class / method | Caller → callee | Main path | Interface/sample only | Test coverage | Origin |
|---|---|---|---|---|---|---|
| Application entry | `bootstrap/.../RagentApplication.java`, `main` | JVM → `SpringApplication.run` | Yes | No | context-load integration test | Upstream |
| HTTP/SSE API | `RAGChatController`, `chat`, `stop` | HTTP → `RAGChatService` | Yes | No | None | Upstream |
| Document upload | `KnowledgeDocumentServiceImpl`, `upload/startChunk/executeChunk` | controller/MQ → storage/parser/chunker | Yes | No | MinerU integration-style test only | Upstream |
| Synchronous ingestion | `IngestionTaskServiceImpl`, `execute/upload` | controller → `IngestionEngine` | Yes | No | None | Upstream |
| Parser selection | `ParserNode.execute`, `DocumentParserSelector.selectByMimeType` | engine → concrete parser | Yes | No | MinerU flow only | Upstream |
| Parsers | Markdown, CSV, Excel, image, MinerU, Tika implementations | selector → `parseStructured` | Conditional by MIME | No | Partial | Upstream |
| Chunking | `ChunkerNode.execute`, `StructuredChunkingService.chunk` | engine → block-aware/legacy strategy | Yes | No | `ChunkPackerTest` covers packing only | Upstream |
| Embedding | `ChunkEmbeddingService.embed` | chunker/service → `EmbeddingService.embedBatch` | Yes | No | live SiliconFlow-style test | Upstream |
| Vector store | `PgVectorStoreService`, `MilvusVectorStoreService` | ingestion → selected backend | Yes | No | live Milvus-style test | Upstream |
| Vector retrieval | `PgRetrieverService`, `MilvusRetrieverService` | vector channels → embedding + backend query | Yes | No | None | Upstream |
| Keyword index/retrieval | `EsKeywordIndexService`, `EsKeywordRetrieverService` | vector decorator/channel → ES | Conditional | No; absent at default `none` | None | Upstream |
| Hybrid retrieval | `MultiChannelRetrievalEngine` | retrieval engine → enabled channels | Yes | No | None | Upstream |
| Result fusion | `FusionPostProcessor.fuseByRrf` | postprocessor chain → RRF | Yes when >1 channel | No | None | Upstream |
| Deduplication | `DeduplicationPostProcessor.process` | postprocessor chain → SHA-256/id key | Yes | No | focused unit test | Upstream |
| Rerank | `RerankPostProcessor.process` | postprocessor chain → `RerankService` | Conditional | No | None | Upstream |
| Query rewrite | `MultiQuestionRewriteService.rewriteWithSplit` | pipeline/eval → term mapping + LLM | Yes | No | Spring/live-model-style tests | Upstream |
| Intent recognition | `IntentResolver`, `DefaultIntentClassifier` | pipeline → Redis/DB intent tree + LLM | Yes | No | integration-style tests | Upstream |
| Prompt building | `RAGPromptService.buildStructuredMessages` | pipeline → templates | Yes | No | None | Upstream |
| LLM call | `RoutingLLMService.chat/streamChat` | pipeline and preprocessing → provider client | Yes | No | None | Upstream |
| Conversation memory | `DefaultConversationMemoryService.load/append` | pipeline/SSE → JDBC store + summary | Yes | No | service integration style | Upstream |
| Redis | `FairDistributedRateLimiter` plus caches/locks/idempotency | chat/cache/init → Redisson/RedisTemplate | Yes | No | None | Upstream |
| PostgreSQL | `schema_pg.sql`, mappers, JDBC stores | most business services → 19 tables + pgvector | Yes | No | indirect integration tests | Upstream |
| RocketMQ | document chunk, KB cleanup, feedback consumers | producer → listener | Yes | No | None | Upstream |
| MCP/tool call | `McpClientAutoConfiguration`, `RetrievalEngine.executeMcpTools` | startup/intent → remote MCP executor | Conditional | Client path real; separate server tools are demos | None | Upstream |
| Rate limiting/queue | `ChatQueueLimiter`, `FairDistributedRateLimiter` | chat service → semaphore/ZSET/Lua/PubSub | Yes | No | None | Upstream |
| Idempotency | submit and consume aspects | annotated HTTP/MQ → Redis locks/state | Yes | No | None | Upstream |
| Circuit breaker/degrade | `ModelHealthStore`, `ModelRoutingExecutor` | routed models → next candidate | Yes | No | None | Upstream |
| Monitoring/trace | `RagTraceAspect`, `StreamChatTraceRunner` | annotated/stream calls → PostgreSQL trace | Yes | No | None | Upstream |
| Existing evaluation | `EvalController.chat` | `/rag/eval` → rewrite/intent/retrieval | Conditional | Retrieval-only endpoint | None | Upstream |

## Important implementation limits

1. `RetrievedChunk` contains only `id`, `text`, and `score`. PG, Milvus, and ES retrieval methods do not restore stored metadata. `DefaultContextFormatter` concatenates only text. Therefore the upstream answer path cannot emit source URL, repository, version, issue/PR state, or defensible chunk-level citations.
2. The default application config sets `rag.keyword.type=none`; the ES keyword channel is not registered. An `enabled: true` channel setting does not make keyword search active by itself.
3. The upstream empty-evidence behavior rejects only when `RetrievalContext.isEmpty()`. It has no explicit source-type checks, version/repository/number conflict checks, low-relevance gate, or structured refusal reason.
4. `EvalController` restores a document name through two PostgreSQL lookups, but it does not return channel traces, run generation, score answers, persist raw experiment records, or select A-E variants.
5. ES synchronization is best-effort after vector writes. Keyword/vector divergence is possible and must be checked before experiments.
6. Model health is kept in one JVM, not distributed. RAG trace is stored in PostgreSQL; no Micrometer, Actuator, or Prometheus dependency was found.
7. The repository has no unit/integration tests for the full chat pipeline, hybrid orchestration, fusion, rerank, prompt construction, citations, evidence refusal, MCP, rate limiting, circuit breaker, or trace. Existing Spring tests often require live infrastructure or providers.

## Infrastructure usage

- PostgreSQL: business data, conversations/summaries, ingestion configuration/logs, RAG traces, pgvector. `schema_pg.sql` defines 22 tables.
- Redis: intent/query caches, locks, HTTP/MQ idempotency, fair chat queue, initialization coordination, summary lock.
- RocketMQ: document chunking, knowledge-base cleanup, feedback processing.
- Object storage: S3-compatible storage or OSS for uploaded sources/assets.
- Elasticsearch: optional BM25 keyword index/retrieval.
- Milvus: optional vector backend; PostgreSQL/pgvector is the configured default.
- MCP: remote tools are registered at startup; the separate `mcp-server` contains weather/ticket/sales sample tools.

## Test and evaluation assessment

Only `bootstrap/src/test` exists. The strongest isolated tests found are `DeduplicationPostProcessorTest`, `ChunkPackerTest`, and `ScheduleRefreshProcessorTest`. Query rewrite, intent, embedding, Milvus, application context, and service tests are Spring or live-infrastructure style. There is no frozen evaluation set or reproducible experiment runner in the upstream commit.
