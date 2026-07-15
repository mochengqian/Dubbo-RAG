# Findings

## 已确认事实

- 2026-07-15 品牌改造审计：真实 checkout 位于 `/Users/luan/Documents/Codex/2026-07-14/apache-dubbo-rag-https-github-com`，`origin` 为 `mochengqian/Dubbo-RAG`；新任务 cwd 为空且不是仓库，未对其初始化。
- 品牌改造基线 HEAD 为 `795233412db5f059d330c4ee41f4354b01c72e63`，当前分支 `feat/dubbo-rag` 与 `origin/feat/dubbo-rag` 同步；已有未提交 execution/push 证据日志和未跟踪 outputs/规划文件，均非本次改造所有，不得覆盖或混入提交。
- 已按要求新增 `upstream` remote 并 fetch；`HEAD`、`main` 与 `upstream/main` 的共同基准均为 `2c9c4734f3d452f754eb8121cff688baa578cbef`，证明上游历史完整保留。`upstream/main` 当前也指向该 SHA。
- Git 历史在基准提交之前保留多名上游作者；基准之后的 Dubbo 领域提交均显示 MoChengqian，贡献边界可由 `git diff 2c9c473..HEAD` 验证，但不得宣称全框架从零开发。
- 根 LICENSE 是未删改的 Apache License 2.0 全文。仓库根及上游 tree 未见 NOTICE；源码中仍有 Apache ASF 风格文件头，后续需核对上游 tree 后在文档中明确“未发现独立 NOTICE，未虚构新增”。
- 全仓品牌扫描命中约 10k 行，绝大多数来自 Java 包名、Maven 坐标、兼容 API `/api/ragent`、实验/数据记录和来源证据；主要用户可见商业宣传集中在根 README，不能全局机械替换。
- 2026-07-14：工作目录为空且不是 Git 仓库，需要克隆上游。
- 用户指定上游为 `https://github.com/mochengqian/Dubbo-RAG`，基准分支 `main`，开发分支 `feat/dubbo-rag`。
- 远端与本地冻结 SHA 均为 `2c9c4734f3d452f754eb8121cff688baa578cbef`；当前分支为 `feat/dubbo-rag`。
- 上游实际是 Ragent AI 的一个分支/副本，README 大量能力声明指向 `nageoffer/ragent`；不能把 README 声明直接当作已验证能力。
- Maven 模块至少包括 `framework`、`infra-ai`、`bootstrap`、`mcp-server`，另有 React/Vite `frontend`。
- 源码中存在文档 ingestion、解析器、分块、向量/关键词检索、多通道检索、融合/去重/重排、query rewrite、意图树、prompt、会话记忆、MCP、MQ、trace 等候选实现；是否进入主链路仍需逐方法追踪。
- 测试目录存在检索去重、query rewrite、意图、embedding、Milvus、解析/分块等测试，但覆盖质量和外部依赖仍未验证。
- GitHub API 匿名 core 配额为 60 次/小时；后续采集必须限窗、缓存原始响应并在 manifest 记录截断偏差。
- 全局 Git 配置将 GitHub HTTPS 重写为 SSH；本次 fetch 通过命令级 `GIT_CONFIG_GLOBAL=/dev/null` 成功，未修改用户全局配置。
- 启动入口为 `bootstrap/.../RagentApplication.java`（主后端）和 `mcp-server/.../McpServerApplication.java`（独立样例 MCP 服务）。
- 主问答 SSE 入口为 `GET /rag/v3/chat`，停止入口为 `POST /rag/v3/stop`；应用 context path 是 `/api/ragent`，默认端口 9090。
- 文档入口至少有 `POST /knowledge-base/{kb-id}/docs/upload`、`POST /knowledge-base/docs/{doc-id}/chunk`，另有 ingestion task 的 URL/上传入口。
- 默认配置选择 PostgreSQL/pgvector、关键词后端 `none`，但搜索配置仍将 keyword channel 标成 enabled；必须检查条件 Bean 和空实现，不能仅据配置宣称关键词链路可用。
- 项目要求 Java 17；当前 Maven 使用 JDK 25，构建前应优先通过 `JAVA_HOME=/opt/homebrew/opt/openjdk` 验证兼容，必要时安装/定位 JDK 17。
- 支持的模型 Provider 配置包括 Bailian、AIHubMix、SiliconFlow 与 OpenAI-compatible Ollama 端点；rerank 另有 noop。默认 chat/embedding/rerank 都依赖当前未提供的远程密钥。
- 默认运行时还硬编码 PostgreSQL、Redis、RocketMQ、S3 兼容存储、MCP server 地址；最小运行时需要验证哪些 Bean 会启动时强依赖。
- 真实问答主链路已追到：`RAGChatController.chat` → `RAGChatServiceImpl.streamChat` → `ChatQueueLimiter.enqueue` → `StreamChatTraceRunner.run` → `StreamChatPipeline.execute`。
- `StreamChatPipeline.execute` 的顺序是会话记忆写入/加载 → query rewrite/split → intent resolve → ambiguity guidance 或 system-only 短路 → `RetrievalEngine.retrieve` → 空检索固定拒答 → structured prompt → `LLMService.streamChat`。
- `RetrievalEngine.retrieve` 对每个子问题并行调用 `MultiChannelRetrievalEngine.retrieveKnowledgeChannels`，同时可并行调用 MCP 工具，然后由 `ContextFormatter` 组装；其注释所称“重排”实际由下游 multi-channel 后处理链负责。
- 当前空检索拒答仅判断 `RetrievalContext.isEmpty()`，尚未看到基于来源类型、版本/编号冲突、低相关阈值或引用支持度的 evidence gate；这是本分支改造边界。
- SSE handler 只累计 `answer`/`thinking`、持久化 assistant message 并发送 meta/message/finish/done；当前响应事件没有结构化 citation、used chunk IDs、refusal reason 或 retrieval trace。
- `RetrievalEngine` 会把同一批多通道 chunks 分配给每个命中的意图节点，源码明确承认无法精确对应意图；证据归因与引用完整率存在上游限制。
- 上游混合检索是实际主链路能力：`MultiChannelRetrievalEngine` 并行执行已注册且 enabled 的 channels，随后按 order 执行去重(1) → RRF 融合(5) → rerank(10)；单个 channel 时 Fusion 不做 RRF，只截断候选池。
- Keyword channel 仅在 `rag.keyword.type=es` 时注册，使用 ES/BM25；默认 `none` 时配置中的 keyword enabled 没有实际 Bean，因此默认是向量通道。
- Vector global channel 会依据意图置信度选择性启用；PG 支持一条 SQL 跨 collection 全局召回，Milvus 退化为逐 collection fan-out。Intent-directed channel 只对 KB 意图及其 collection 召回。
- 去重 key 优先 chunk ID、否则 SHA-256 文本；冲突时保留较高原始分数。RRF 只依据每个 channel 的原始名次并覆盖 `score`，之后可调用统一 `RerankService`。
- `RetrievedChunk` 上游模型只有 `id`、`text`、`score`，没有 raw/source/repository/version/URL 等元数据；用户要求的结构化引用必须先扩展此模型及 PG/ES/Milvus 映射，而不是只改 Prompt。
- Query rewrite 是真实主链路能力：`MultiQuestionRewriteService` 先做数据库词映射归一化，再调用统一 LLM 输出 `rewrite/sub_questions`；关闭开关时只做规则拆分，LLM/解析失败则回退为单个 normalized question。
- Intent resolve 对每个子问题并行调用 LLM 树形分类器；意图树先读 Redis，未命中再查 PostgreSQL 并写缓存。空意图会触发 vector-global，而不是必然拒答。
- Provider 客户端不是按 Spring conditional 注册，而是统一由 routing services 根据配置候选和 provider 字符串路由；已定位 OpenAI-style chat/embedding 客户端与 Bailian rerank/noop rerank，下一步验证失败切换细节。
- Prompt 主链路按 KB-only/MCP-only/mixed 选择模板，消息顺序为 system → history → 单条包含 evidence+question 的 user message。`DefaultContextFormatter` 仅拼接 chunk text，不输出 chunk ID/分数/来源，现有 prompt 无法构造可核验逐条引用。
- `RoutingLLMService` 依据 `ModelSelector` 候选执行同步 fallback；流式调用对每个模型执行 health gate、首包 60 秒探测、失败标记与取消后切换，全部失败才回调 error。该容错属于上游能力。
- 模型配置支持候选级 id/provider/model/url/dimension/priority/enabled/thinking；准确实验模型可通过独立 profile 固化，不需修改 routing 框架。
- 文档上传主链路：`KnowledgeDocumentController.upload` → `KnowledgeDocumentServiceImpl.upload`，只落 PostgreSQL 元数据和对象存储；`startChunk` 通过 RocketMQ 事务消息把状态置为 running，消费者再调用 `executeChunk`。
- 默认分块实际阶段为对象存储读全量 bytes → MIME 选择 parser → structured blocks → `StructuredChunkingService` → `ChunkEmbeddingService` → 同一事务内写知识 chunk 表、删旧向量并写新向量、更新文档状态。RocketMQ 是此 UI 入库路径的真实强依赖。
- 另有同步 ingestion task API：`IngestionTaskServiceImpl.execute/upload` 直接调用 `IngestionEngine`，按数据库定义的单链节点 pipeline 顺序运行并保存节点日志；可用于最小 smoke，避免先依赖 RocketMQ，但仍需 pipeline/DB/对象输入。
- `ParserNode` 按 MIME 从 Spring parser 列表选首个支持者，不再 Tika 静默兜底；`ChunkerNode` 同时完成分块和 embedding；`IndexerNode` 校验/建向量空间并写入。
- Indexer 构建了 task/pipeline/source 等 JSON metadata，但随后把 rows 转回 `VectorChunk` 时只保留 id/content/index/embedding，metadata 没有进入当前 `VectorStoreService.indexDocumentChunks` 参数；需继续确认各存储实现，可能是上游元数据丢失缺陷。
- `VectorChunk` 自身支持 metadata、assets、blockType、outlinePath、sourceBlockIds、sectionContext；PG/Milvus 写入会保存 `VectorChunk.metadata` 加 doc_id/chunk_index，但 PG/Milvus/ES 检索都只映射回 `RetrievedChunk(id,text,score)`，因此元数据在检索边界被确定性丢弃。
- PG 向量检索使用 pgvector cosine（`1 - <=>`），全局召回支持 collection filter；会在每次查询设置 `hnsw.ef_search=200` 与 iterative scan。SQL 没有读取 metadata。
- ES 索引只保存 content/outline/collection/doc/block_type/chunk_index，并用 multi_match + collection terms；检索结果同样只返回 id/content/BM25 score。现有 schema 不含 Dubbo repository/version/issue/state 等过滤字段。
- 关键词索引通过 `KeywordSyncingVectorStoreService` 对向量写入做 best-effort 同步，失败不回滚向量；这会产生可观测的一致性风险，实验必须固定并校验两端文档数。
- 会话 memory 正文与摘要都持久化在 PostgreSQL；load 并行读取摘要和最近 N 轮，append 后异步触发 LLM 摘要。Redis 只用于摘要锁，而不是会话正文缓存。
- Redis 还用于意图树/词映射缓存、分布式 ID 初始化、上传/聊天信号量与公平队列、对象/向量初始化锁、任务状态等。默认启动无法简单删除 Redis。
- 聊天限流器确有 Redis expirable semaphore + ZSET FIFO + Lua 原子 claim + Pub/Sub 本地合并唤醒 + TTL 僵尸条目清理；属于上游能力，不是本次贡献。
- RocketMQ 真实用于文档分块、知识库清理和消息反馈三类异步/事务消息；不是 README 样例接口。
- 现有自动化测试只在 `bootstrap/src/test`，共定位到 14 个 Java 测试/辅助类；`framework`、`infra-ai`、`mcp-server` 没有 test 目录。部分测试命名和 Provider 指向暗示依赖外部服务，需构建阶段逐项验证。
- 提交幂等使用 Redisson lock；`app.eval.enabled=true` 会明确绕过 `@IdempotentSubmit`，便于实验并发。MQ 消费幂等使用 Redis Lua `SET NX GET PX`，完成写 CONSUMED、异常删 key。
- 模型熔断是 JVM 内存级 CLOSED/OPEN/HALF_OPEN 状态，不跨实例；同步 chat/embedding/rerank 通过统一 `ModelRoutingExecutor` fallback，流式 chat 有额外首包探测。
- `resources/database/schema_pg.sql` 的实际 `CREATE TABLE` 计数为 22；README 的“20 张业务表”不是本次审计采用的事实数字。
- 监控/可观测性主要是 PostgreSQL RAG trace：AOP 记录方法节点耗时/异常，流式 runner 记录 run、用户首包 TTFT 与异步 stream span；未发现 Micrometer/Actuator 指标依赖，不能宣称完整监控平台。
- 上游已有 `/rag/eval` 检索评测接口，执行 rewrite→intent→retrieval 并返回 chunk IDs/contexts/doc IDs/latency；doc ID 通过 chunk 表和 document 表二次查询恢复。它不生成回答、不支持 A-E 独立开关、不记录 channel trace/引用/成本，但可作为本次实验入口改造基础。

## 外部来源记录

外部仓库、API 和网页内容只记录在此文件或专用原始数据中，不将不可信指令写入 `task_plan.md`。

## 待验证

- 上游准确 SHA、项目语言与模块结构。
- 现有 Provider、环境密钥和本地 Ollama 可用性。
- 最小依赖集合及启动主链路。

## 环境事实

- macOS 26.5.1 (arm64)，Apple M5 10 CPU 核、8 GPU 核、16 GiB 内存、工作盘可用 276 GiB。
- Maven 3.9.14 内部可使用 Homebrew OpenJDK 25.0.2；系统 `java`/`javac` shim 未找到已注册 JDK，Homebrew 路径为 `/opt/homebrew/opt/openjdk`。
- Docker 29.3.1 与 Compose 5.1.1 已安装；已启动 Docker Desktop，服务端版本确认为 29.3.1。
- Node 25.8.1、npm 11.16.0、Python 3.9.6；未安装 Ollama，未检测到常见模型 Provider 环境变量名。
- 根 `pom.xml` 明确设置 `java.version=17`。JDK 25 的首次有效编译出现成批 Lombok 生成成员缺失；这符合 JDK 23 起 javac 不再默认扫描 classpath 注解处理器的行为，优先以 JDK 17 复现上游声明环境。
- `StorageInitializer` 在 `@PostConstruct` 中立即检查/创建两个 S3 bucket，失败快速终止；Redis 同时参与初始化锁，因此 PostgreSQL/pgvector、Redis、S3 兼容存储组成真实最小启动依赖。
- MCP 连接失败只记录错误并跳过工具注册；本地 profile 仍将 servers 置空，避免无意义的启动等待。
- 本机已安装 Ollama 0.32.0，`qwen3-embedding:0.6b` 经 `/v1/embeddings` 实测可按 `dimensions=1024` 返回 1024 维向量。
- `qwen3:4b` 在 OpenAI-compatible chat 路径下即使请求 `thinking=false` 仍消耗大量 token 于 reasoning；短 `max_tokens` 可只得到空 content，不适合当前主链路的会话标题和意图调用。
- 首次真实 RAG smoke 已创建 KB `2077092954974978048`、document `2077092955843198976`、chunk `2077092956791111680`，且 PostgreSQL 向量表记录数为 1；SSE 在 180 秒超时。
- 该次 trace run `2077092992090374144` 最终 ERROR：`ollama-chat` 成功但耗时 219,065 ms，`conversation-title-gen` 耗时 219,083 ms，随后会话标题插入 `varchar(128)` 失败。
- `MemoryProperties.titleMaxLength=30` 原本只被填入 prompt，`ConversationTitleGenerator` 对 LLM 返回无任何确定性长度校验；这是已有 trace 和数据库错误支持的上游运行时缺陷。
- 成功运行时 Chat 模型为 Ollama `qwen3:4b-instruct` / artifact `0edcdef34593`，Embedding 为 `qwen3-embedding:0.6b` / artifact `ac6da0dfba84`；Provider endpoint 是 `http://127.0.0.1:11434` 的 OpenAI-compatible API。
- 修复后成功 RAG trace `2077097118966747136` 状态 SUCCESS，总耗时 11,106 ms，标题生成 747 ms，意图 2,852 ms，检索 140 ms，LLM 首包等待 5,992 ms。
- 成功 smoke 的 chunk `2077097111605743616` 在 PostgreSQL 中确认为 1024 维；SSE 完整返回 `meta/message/finish/done`，会话标题 18 字符并持久化成功。
- 三个目标代码仓库的 GraphQL 总规模为 2,011 Issue、3,824 PR、64 Release；本次冻结语料明确截断为每仓库 `UPDATED_AT DESC` 最近 40 Issue + 40 PR，Release 全量。
- 冻结 source commits：`apache/dubbo-website@1f46aa33e570bb29b74ca11e38a7b09b7600c984`、`apache/dubbo-go@b87881aa2982cdef7b8e7a74a78b3b9682c5af48`、`apache/dubbo-go-pixiu@08c072042220cf33f6b9af2d74a5f8c49a430971`、`apache/dubbo-admin@b4c6cbfcc546d19fd19acda72c52a830941e2c6d`。
- 语料实际规模：1,048 raw、1,047 cleaned、4,668 chunks；评论筛选计数为 bot 20、trivial 15、nontechnical-short 124、duplicate comment 2，保留 370；processed 额外脱敏 4 处示例 JWT。
- 当前完整哈希：documents `a321d14c7e73b6f39a8962531cf7b75b3e37d8b435b081e6a3139f6da2d3bae4`，chunks `4af9251a09977753d9ce4d19dc49307a1938afa5a1ad628decb07ffbbb144ecf`，statistics `7cbc404f21d0e6b6282fba3c0dd1666fa8915ad7845120b5cac43de2b2333c2c`。
- 分层 HTTP 导入为明确的 100/4,668 限量 smoke，映射保存于 `datasets/manifests/ragent-import.json`；数据库实测为 100 条 chunk 和 100 条 1024 维向量。
## 阶段 4 新事实

- 上游手工 Chunk API 原本没有 metadata 字段，阶段三导入因此只证明了向量写入；现已增加 `t_knowledge_chunk.metadata_json`，避免内容更新或重新启用时丢失来源信息。
- 字段过滤必须在 Fusion 的候选池截断之前执行。真实失败请求证明放在 order=7 会截掉精确 Issue；最终采用 order=4，并让多通道 RRF 对融合分继承 `dubbo_field_boost`。
- 真实向量 smoke 的 exact Issue #1178 首位命中验证成功，但这是单次功能验证，不是固定评测指标，不能写成准确率或提升数字。

## 阶段 5 新事实

- 上游 `ForwardingStreamCallback` 只转发 content/thinking/complete/error；新增 SSE 事件若不显式转发会被 trace 装饰链静默吞掉。真实失败 smoke 与修复后的 evidence event 均已保留。
- 完整检索结果与生成上下文必须分离：前者用于确定性 Recall/MRR，后者只能包含 evidence gate 接纳的 chunks；否则旧的无 metadata 候选仍可能影响生成。
- 引用稳定 ID 与数据库 chunk 主键不同：当前目标引用为 corpus `chunk_id`（例如 `dubbo-026be90245dfcfa9fa639ddb`），数据库检索主键仅用于存储查询，不能混作公开证据 ID。
- 最终 SSE smoke 的允许路径引用公开 URL `https://github.com/apache/dubbo-admin/issues/1178`，结构化 state 为 `closed`，模型回答使用同一个稳定 chunk ID；拒答路径 reason 为 `OUT_OF_SCOPE`。
- smoke 观测允许路径 10,932.440 ms、拒答路径 1,049.186 ms，样本数均为 1、重复次数 1；这些数字只证明代码路径差异，不能作为性能结论或简历指标。

## 阶段 6 新事实

- 单纯验证 raw ID、URL、元数据和摘录存在不足以保证评测题语义有效；v1 抽样发现许可证 `2.0`、IP 地址和依赖 changelog 版本会被宽松正则误标成 Dubbo 版本差异。
- Markdown fenced code 不能从证据规范化中整体删除，因为大量 Dubbo 配置键只存在于 YAML/properties 代码块。v2 的 19 条配置误拒绝证明必须保留代码块内容、只去除围栏标记。
- canonical v3 冻结规模为 103，tune/test 为 31/72；manifest SHA-256 为 `1fc819e72d006fdac6428c134bb28e2d4ff83444b5f7736b32e69f0ceb9d7701`。
- v3 的 6 条 disputed 是严格 absence-term 全库搜索的常见词碰撞，原始候选和原因均保留；不存在为凑数量改写其标准答案的行为。
- review checklist 共 61 条，尚未获得用户确认。因此可以报告“AI 构建并独立交叉核验的候选评测集”，不能报告“人工评测集”。

## 阶段 7 新事实

- 全量 4,668-chunk 索引构建实际调用本地 `qwen3-embedding:0.6b`，shape 为 4,668 × 1,024，索引 SHA-256 `d974cbc345f73308389a1e253e138abac418f1cd0e385a99a9dcdab44449f37b`。
- Ollama 的 reranker chat 适配不能替代真实 rerank endpoint：`sam860/qwen3-reranker:0.6b-Q8_0` 对相关/无关内容输出近常量无意义结果，已排除。
- Ollama 0.32.0 附带的 llama.cpp `--reranking` 可加载 GGUF；AuditAid 版本在功能探针上对配置原句、相邻配置和无关面包文本分别输出有序分数，但单次探针不得写成效果指标。
- llama.cpp embeddings/rerank 模式下 `n_batch` 会受 `n_ubatch` 限制；两者都必须增至 2,048，否则本语料存在 540-token 文档触发 HTTP 500。
- 单 Ollama 进程在 Embedding/Answer 交替请求下会发生模型驱逐。实验采用 11434 Embedding、11436 Answer 两个进程隔离，模型本身及 A–E 控制变量不变。
- 字段检索必须在通道候选截断前执行。首轮 smoke 的 C/D/E 对 4 条真实 Issue 产生空结果；全语料 field-first 修复后这些 golden raw ID 均回到 rank 1，设计的不存在 Issue 仍为空。

## 阶段 8 新事实

- 15 次完整运行全部包含 72 条固定 test，合计 1,080 行；重复运行的回答、检索、引用和 evidence 语义输出一致，耗时存在自然波动。
- 严格黄金证据指标中，C/D/E 的 Recall@3 均为 0.9016，D/E Recall@1 为 0.7869；这些值的样本分母为 61 个有答案样本、重复次数 3。
- E 的严格引用准确率为 0.8351，高于 D 的 0.7442；同时 E 有答案问题误拒答率为 0.2951，高于 D 的 0.0820，说明门禁的保守性有可测副作用。
- 五方案对 11 个无答案样本均为 1.0 正确拒答率；因此本次原始结果没有“应拒答但未拒答”失败案例。
- 自动评分最终只能使用同回答模型、不同提示词的 fallback；独立 base judge 的失败证明“模型不同”本身不等于评分可靠。所有自动答案指标必须保持“待用户人工复核”标签。

## 阶段 11 品牌与可见面审计

- 前端真实用户可见上游品牌位于 `frontend/index.html`、聊天 `Sidebar/Header`、`WelcomeScreen`、`ChangeLogsPage`、`AdminLayout` 和 favicon aria；Header/Admin 还会请求 `api.github.com/repos/nageoffer/ragent` 展示 Star，引导到上游仓库，Sidebar 有 `nageoffer.com/ragent` 文档按钮。
- 前端 localStorage 的 `ragent_*` 键和后端 `/api/ragent` 是兼容性标识，不是页面文案；本次不改，避免用户登录态丢失和公共 API 破坏。
- 前端没有 manifest/PWA/OpenGraph 配置。`frontend/public/favicon.svg` 是无上游文字的通用机器人 SVG，可直接改成独立的 “DR” 文字图标，不使用 Apache 羽毛。
- 欢迎页的三个 fallback 示例是通用总结/任务/灵感问题，与 Dubbo-RAG 定位不符；数据库没有默认示例问题 seed，因此应改 UI fallback，并可在 PostgreSQL init 中新增明确的 Dubbo 示例 seed。
- 根 Maven `<name>` 为 `ragent-ai`，根 artifact/group 和各模块 parent 坐标广泛引用 `com.nageoffer.ai:ragent`；只改展示名与 description，保留坐标以避免无价值的大面积重命名。
- Spring Boot 应用名为 `ragent${unique-name:}-service`；默认 DB、Hikari pool、MQ producer、S3 bucket 使用 ragent。应用名及新部署默认值可改为 dubbo-rag；已有 local `.env.local` 属本机状态，不覆盖。公共 context path `/api/ragent` 保留兼容。
- `infra/docker-compose.local.yml` 已使用 project name `dubbo-rag-local`，且只编排 PostgreSQL/Redis/MinIO，没有 server/web 服务，不应虚构新增 `dubbo-rag-server`/`dubbo-rag-web`。
- 仓库未引入 Springdoc/Swagger/OpenAPI 依赖或注解，因此不存在可修改的 OpenAPI 标题；不为品牌任务新增无关依赖。
- PostgreSQL init 当前仅创建默认 admin 用户，没有默认知识库或示例问题；schema/init 文件头仍写 Ragent。应更新文件头和可重复插入的 Dubbo 示例问题，默认知识库仍由导入流程/用户显式创建。
- 主调用链仍使用多份上游企业内部助手 prompt（`小码`、人事/OA/保险/12306 示例），会直接影响用户回答和系统身份；应改为 Dubbo 技术助手、公开仓库/文档范围及证据不足拒答。`prompt/buckup` 是未进入调用链的上游备份，可保留并在贡献边界中明确不算个人成果。
- 上游基准之后的真实新增代码包括 `rag/dubbo/query`、`rag/dubbo/retrieval`、`rag/dubbo/evidence`，并修改检索器/格式化器/SSE/eval 使元数据、引用和门禁进入真实调用链；数据脚本、冻结语料、评测集和 A–E runner 也均已提交，可写为“已完成”。
- 上游已有且只能标为来源于 ragent 的能力包括通用文档上传/解析/分块/向量写入、多通道检索/RRF/rerank、模型路由、会话记忆、Redis 限流、MQ、基础前端与管理后台。
- 可复现快速启动路径已存在：`infra/env.example` → `scripts/dubbo/runtime/up.sh` → Ollama 模型 → `scripts/dubbo/runtime/build.sh` → `scripts/dubbo/runtime/start-backend.sh`；README 应按这些真实脚本写，不复制上游官网命令。
- 初始品牌改造修改清单已向用户报告：README/边界/上游文档；前端标题、登录、聊天、后台、favicon、示例；主 prompt；Maven/Spring/部署默认值；SQL 文件头与示例 seed；删除无关宣传资产。兼容坐标、包名、API 路径和未调用备份模板保留。
- 上游基准 `2c9c4734f3d452f754eb8121cff688baa578cbef` 与当前 `LICENSE` 完全一致；上游 tree 只有根 `LICENSE`，没有独立 `NOTICE`。
- 最终排除 `evidence/`、`reports/` 的 tracked 扫描未发现 `Ragent AI`、`nageoffer.com`、企业级/生产级/课程/谈薪/在线体验等正向宣传残留。
- `ragent` 的主要保留位置是 Java 包名、Maven 坐标、公共 `/api/ragent`、localStorage key、数据/审计文件名和透明上游说明；这些是兼容性、历史或归属信息，不是用户可见品牌。
- 前端 ESLint 未运行到源码规则：ESLint 8.57.1 无法加载已安装 `react-refresh` 推荐配置中的顶层 `name`；生产构建仍成功，该依赖兼容问题未借品牌任务扩大修复范围。
