# 贡献边界

本文档用于区分上游 ragent 已有能力、mochengqian 在本仓库中完成的 Dubbo 领域改造，以及尚未完成的计划。状态以 Git 历史、源码调用链和可复现文件为准，不以 README 宣传文字为证据。

上游基准：`2c9c4734f3d452f754eb8121cff688baa578cbef`。

## 能力与证据

| 能力 | 状态 | 来源 | 证据 |
|---|---|---|---|
| Spring Boot 应用与 SSE 问答入口 | 已存在 | 上游 ragent | `RagentApplication`、`RAGChatController` |
| 通用文档上传、解析、分块与入库 | 已存在 | 上游 ragent | `KnowledgeDocumentServiceImpl`、`IngestionEngine`、`ParserNode`、`ChunkerNode` |
| 通用向量检索 | 已存在 | 上游 ragent | `PgRetrieverService`、`MilvusRetrieverService` |
| 多通道检索、去重、RRF 与 rerank | 已存在 | 上游 ragent | `MultiChannelRetrievalEngine`、`DeduplicationPostProcessor`、`FusionPostProcessor`、`RerankPostProcessor` |
| 模型 Provider 抽象、路由与 fallback | 已存在 | 上游 ragent | `infra-ai`、`RoutingLLMService`、`ModelRoutingExecutor` |
| Query Rewrite 与通用意图树 | 已存在 | 上游 ragent | `MultiQuestionRewriteService`、`DefaultIntentClassifier` |
| 会话、摘要和标题管理 | 已存在 | 上游 ragent | `DefaultConversationMemoryService`、`ConversationTitleGenerator` |
| Redis 队列、限流、幂等与缓存 | 已存在 | 上游 ragent | `ChatQueueLimiter`、`FairDistributedRateLimiter`、framework Redis/Lua 代码 |
| MQ 异步分块、知识库清理和反馈 | 已存在 | 上游 ragent | `KnowledgeDocumentChunkConsumer`、`KnowledgeBaseCleanupConsumer`、`MessageFeedbackConsumer` |
| 基础聊天页和管理后台 | 已存在 | 上游 ragent | `frontend/src/` 在上游基准中的历史 |
| Dubbo 本地可复现运行配置 | 已完成 | mochengqian | commit `fb696ce`；`infra/`、`application-local.yaml`、`scripts/dubbo/runtime/` |
| Dubbo 公开资料采集、清洗、去重和分块 | 已完成 | mochengqian | commit `4136c20`；`scripts/dubbo/collect/`、`clean/`、`chunk/`、`datasets/` |
| Dubbo 元数据持久化与引用模型 | 已完成 | mochengqian | commit `74a89a2`；`KnowledgeChunkCreateRequest`、`KnowledgeChunkDO`、`ChunkCitation` |
| 配置项、类、异常、错误签名、仓库、版本、Issue/PR/Release 解析 | 已完成 | mochengqian | commit `74a89a2`；`rag/dubbo/query/DubboQueryParser.java` |
| repository/source/state/Issue/PR/Release 字段过滤与精确命中加权 | 已完成并接入主链路 | mochengqian | commits `c4fa21c`、`fdfe8ee`；`DubboFieldedRetrievalPostProcessor`、`MultiChannelRetrievalEngine` |
| PG、Milvus、ES 检索引用元数据透传 | 已完成 | mochengqian | commit `74a89a2`；三个 Retriever 与 `EsKeywordIndexService` 的 diff |
| 带 chunk、仓库、URL 的结构化引用 | 后端已完成 | mochengqian | commit `4b28227`；`DefaultContextFormatter`、`EvalResponse`、SSE `evidence` 事件 |
| 证据不足拒答 | 已完成并在 LLM 前执行 | mochengqian | commit `4b28227`；`DubboEvidenceGate`、`RetrievalEngine`、`StreamChatPipeline` |
| Dubbo 固定候选评测集 | 已完成；待人工确认 | mochengqian | commit `6d5013e`；`datasets/evaluation/v3/`，manifest 中 `user_confirmed=false` |
| A–E 检索对比与失败分析 | 已完成；自动评分待人工复核 | mochengqian | commits `8c075d6`、`da5dfe4`、`703f530`、`c55fa15`；`experiments/`、`reports/` |
| Dubbo-RAG 用户可见品牌与项目说明 | 已完成 | mochengqian | `README.md`、`UPSTREAM.md`、本文件、`frontend/` 当前 diff |
| 前端结构化引用详情面板 | 规划中 | mochengqian | 后端已有事件；`frontend/src` 尚无 citation/evidence 消费代码 |
| GitHub Issue/PR/Release 持续增量同步 | 规划中 | mochengqian | 当前仅有冻结采集脚本，没有定时增量同步调用链 |
| 面向生产的高可用、容量与安全验证 | 未实现/未验证 | 不应声明 | 无生产部署、流量、SLO 或容量证据 |

## mochengqian 已完成的范围

已完成范围以 `git diff 2c9c4734f3d452f754eb8121cff688baa578cbef..HEAD` 为准，核心包括：

- Dubbo 领域语料与可复现数据治理；
- 查询字段解析与检索前字段适配；
- 来源元数据、稳定引用和回答前证据门禁；
- 固定候选评测集、检索对比实验和失败证据；
- 本地复现脚本、项目维护文档和 Dubbo-RAG 用户可见品牌。

“已完成”不等于覆盖全部 Dubbo 历史，也不等于已在生产环境验证。

## 规划中的范围

- 定时增量抓取并处理 GitHub 状态变化；
- 前端展示结构化来源列表、拒答原因和检索 trace；
- 扩展字段解析规则并补充人工审核样本；
- 在更多模型、硬件与语料时间窗上复现实验。

上述内容在进入真实调用链并有测试之前，不能作为已实现成果描述。

## 不应作为个人成果描述的能力

- 上游通用 RAG 框架、Java 包结构和 Maven 模块；
- 上游已有的模型路由、Provider 客户端和健康状态管理；
- 上游已有的文档 Pipeline、解析器、分块、向量存储和通用检索；
- 上游已有的会话、摘要、限流、熔断、幂等、MQ、MCP 和管理界面；
- `mcp-server` 中的 weather/ticket/sales 示例；
- `prompt/buckup/` 与其他没有进入当前真实调用链的实验性代码；
- 任何没有原始结果、测试、commit 或调用链证据的效果、性能和规模声明。

正确表述示例：

> 本项目由 mochengqian 独立完成 Dubbo 领域数据、检索适配、评测体系和项目维护。通用 RAG 框架基于开源项目 ragent 修改。

不正确的归因方式是把 RAG 框架、模型路由、通用入库、会话和管理后台等上游能力计入 mochengqian 的个人实现范围。

Modifications Copyright 2026 mochengqian
