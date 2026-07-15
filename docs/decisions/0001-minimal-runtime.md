# 0001：最小可复现运行环境

- 状态：已接受
- 日期：2026-07-15（Asia/Shanghai）
- 上游基准：`2c9c4734f3d452f754eb8121cff688baa578cbef`

## 决策

第一阶段仅启动 PostgreSQL/pgvector、Redis 和 S3 兼容对象存储。PostgreSQL 本地镜像在构建时直接 `COPY` 上游的 `schema_pg.sql` 与 `init_data_pg.sql`，避免复制文件发生初始化脚本漂移，也规避 Docker Desktop 对工作目录运行时 bind mount 的启动阻塞。第三份本地 SQL 将向量列从上游默认 1536 调整为 1024，以适配 639MB 的 `qwen3-embedding:0.6b`，同时保持上游 schema 原文件不变。关键词检索保持 `none`，向量后端使用上游已支持的 `pg`，MCP 服务器列表置空，Query Rewrite 与 Rerank 在基础健康检查阶段关闭。

依赖镜像固定为精确标签；所有口令和端点均由环境变量提供，只提交 `infra/env.example`。本机实际值写入被 Git 忽略的 `infra/.env.local`。

## 理由

上游启动阶段的 `StorageInitializer` 会立即访问 Redis 与对象存储并采用快速失败策略，因此三项依赖都是后端真实启动的最小集合。RocketMQ 仅在异步文档切分链路需要，Elasticsearch 仅在关键词通道需要，二者在基础健康检查成功后再引入并保留独立失败证据。

## 验证条件

1. 三个容器健康；
2. pgvector 扩展及上游 22 张表初始化成功；
3. 后端以 `local` profile 启动；
4. 至少一个 HTTP API 请求成功；
5. 最小知识写入和 RAG SSE 请求成功。

## 验证结果

上述五项均已实际执行。本地 Chat 固定为 Ollama `qwen3:4b-instruct`（artifact ID `0edcdef34593`），Embedding 固定为 `qwen3-embedding:0.6b`（artifact ID `ac6da0dfba84`）和 1024 维。成功 RAG trace `2077097118966747136` 耗时 11,106 ms，这只是一次 smoke 观测，不作为性能基准。
