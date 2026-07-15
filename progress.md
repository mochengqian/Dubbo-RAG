# Progress

## 2026-07-14

- 已读取并启用 `project-owner` 与 `planning-with-files-zh` 技能。
- 已确认初始目录不是 Git 仓库。
- 已建立十阶段持久化执行计划。
- 当前阶段：1（环境检测、上游冻结、源码事实审计）。
- 已完成环境探测并保存到 `evidence/environment/environment-audit.txt`。
- 已冻结并检出上游 SHA `2c9c4734f3d452f754eb8121cff688baa578cbef`。
- 已创建 `feat/dubbo-rag` 分支。
- 已开始读取 README、Maven 模块与全量源码文件清单；README 声明暂不视为源码事实。
- 已定位主启动入口、SSE API、文档/ingestion API 候选，以及默认基础设施与模型 Provider 配置。
- 一次 `rg` glob 转义错误已记录并修正，后续静态检索成功。
- 已逐方法追踪主问答链路至记忆、改写、意图、检索、Prompt、LLM 和 SSE 持久化。
- 已确认上游只有“空检索”级拒答，尚无用户要求的字段化证据门禁和结构化引用输出。
- 已逐方法验证上游并行多通道、去重、RRF 融合和 rerank 的真实实现及默认启用条件；这些将明确列为上游能力。
- 已验证 query rewrite/split 与意图分类实现、失败回退路径，以及 Provider 客户端候选范围。
- 已验证 Prompt 证据拼接与 LLM routing/fallback 主链路，确认结构化 citation 缺口位于数据模型和编排层。
- 已追踪知识文档上传/异步分块和同步 ingestion pipeline 两条真实入库链路，确认 RocketMQ 与同步替代路径的边界。
- 已验证 PG、Milvus、ES 写入与检索字段映射，确认上游元数据在 `RetrievedChunk` 边界丢失，这是领域引用改造的核心代码证据。
- 已审计会话记忆、Redis、分布式限流、RocketMQ 使用位置和现有测试目录边界。
- 已审计提交/MQ 幂等、模型熔断/降级、RAG trace 和上游 eval 入口，明确可复用与不可宣称边界。
- 阶段 1 已完成并提交：`6234d69 docs: add repository and runtime audit`。
- 阶段 1 产物：3 份审计文档、28 项机器能力清单、上游 baseline JSON、环境/命令/源码阅读原始日志。
- 一致性修正：数据库 schema 实际为 22 张表，已替代 README/初稿数字。
- 当前进入阶段 2：最小可运行环境。
- 阶段 2 首次 Maven package 因 Maven Central 内容长度不完整失败；重试后依赖下载完成并进入 Java 编译，JDK 25 下 Lombok 注解处理未生效，错误已完整保留。
- 已启动 Docker Desktop并确认 daemon 29.3.1 可用。
- 已新增固定镜像的最小 Compose（pgvector、Redis、MinIO）、无密钥示例环境文件、被忽略的本机环境文件与 `local` Spring profile。
- 已确认上游目标是 Java 17，正在安装 JDK 17 并拉取三个基础容器镜像。

## 2026-07-15

- Homebrew OpenJDK 17.0.19 下 Maven clean package 已成功；默认 JDK 25 失败日志保留。
- Compose 服务 PostgreSQL/pgvector、Redis、MinIO 均已健康，数据库 schema 为 22 张表，向量维度已以本地迁移固定为 1024。
- `local` profile 后端已在 9090 启动，登录、受保护设置 API、Redis PONG、MinIO bucket 初始化均有真实日志。
- 已下载 `qwen3:4b` 和 `qwen3-embedding:0.6b`；后者 OpenAI-compatible embedding 返回确认为 1024 维。
- 最小知识库、文档和 chunk 已通过真实 API 创建，并在 `t_knowledge_vector` 确认 1 条 1024 维向量。
- 首个 RAG SSE 请求失败已由 PostgreSQL trace 定位为会话标题超长，不是检索或向量写入失败。
- 已为 `ConversationTitleGenerator` 增加按配置和数据库列上限的确定性截断，4 个新增单测全部通过。
- 正在下载不输出思考链的 `qwen3:4b-instruct` 作为本地 Chat 模型，完成后将重建并重跑 RAG smoke。
- `qwen3:4b-instruct` 已下载，原始 chat 验证在 0.866 秒内精确返回 `OLLAMA_OK`，未输出 reasoning。
- 重建后的真实 RAG smoke 已成功：创建 KB/document/chunk、写入 1024 维向量、检索、流式回答和会话持久化均完成。
- 成功 trace `2077097118966747136` 总耗时 11,106 ms，检索 140 ms；这是 smoke 观测而非实验指标。
- 阶段 2 已完成并提交：`fb696ce chore: add reproducible local runtime`。
- 当前进入阶段 3：Dubbo 结构化数据采集、清洗、去重、分块与统计。
- GitHub 认证账号 core quota 为 5,000；已估算三个代码仓库共 2,011 Issue、3,824 PR、64 Release，决定每仓库取最近 40 Issue + 40 PR 和全部 Release。
- 官方文档 Git sparse clone 与 raw host 分别超时；改用 Tree + 认证 Blob API 后成功采集 744 条冻结文档。
- GitHub GraphQL 成功采集 304 条结构化记录：240 条 Issue/PR 和 64 条 Release；原始 GraphQL 响应已保留。
- 数据 pipeline 实际输出 1,048 原始记录、1,047 清洗记录和 4,668 chunks；过滤原因、缺失率、分布、manifest 和 SHA-256 均由脚本生成。
- 数据不变条件检查通过：必填字段、唯一 ID、引用完整性、内容哈希和 chunk 上限；下游流水线重跑后四个核心文件 SHA-256 完全一致。
- 敏感模式检查发现上游 Pixiu 文档有 4 处重复的完整示例 JWT；raw 层保留原文，processed 层自动替换为占位符并重建 chunk。
- 已通过真实 HTTP API 分层导入 100/4,668 chunks；PostgreSQL 确认 collection `dubbo_corpus_4af9251a0997` 有 100 条 1024 维向量，未宣称为全量导入。
- 阶段 3 已完成并提交：`4136c20 feat: add dubbo corpus collection pipeline`。
- 当前进入阶段 4：Dubbo 元数据、查询解析和字段化混合检索适配。

## 验证状态

| 检查 | 结果 | 证据 |
|---|---|---|
| 初始 Git 状态 | 非 Git 仓库 | 首次终端输出；后续归档到执行日志 |
| 上游 SHA | 远端、本地一致 | `evidence/commands/execution.log` 与对应 stdout |
| 环境检测 | 完成；Docker daemon、Java shim、模型密钥存在阻塞/缺口 | `evidence/environment/environment-audit.txt` |
## 2026-07-15 阶段 4：元数据与查询解析

- 新增确定性 Dubbo 查询解析器，覆盖 repository、version、配置键、类/异常、错误签名、Issue/PR/Release、source type 和 state。
- `RetrievedChunk` 增加后端原始 metadata 与稳定 `ChunkCitation` 投影。
- PG、Milvus、ES 检索结果均开始透传引用元数据；ES 索引限制为受控字段白名单。
- Java 17 下 10 个聚焦测试通过；未显式指定 JDK 的失败作为环境证据保留。
- 字段适配接入 `MultiChannelRetrievalEngine`，在 Fusion 截断前处理 repository/source/state/Issue/PR/Release 冲突，并对 config/version/class/exception 等精确命中加权。
- 新 metadata collection `dubbo_corpus_4af9251a0997_meta_v1` 真实导入 100 条；SQL 验证 100 条均有 raw_id/repository/url，向量维度均为 1024。
- 首次 smoke 暴露 exact candidate 被提前截断；修复后相同 `dubbo-admin issue #1178` 查询的首个 chunk 为该公开 Issue 的映射 chunk，验证脚本退出 0。

## 2026-07-15 阶段 5：结构化引用与证据门禁

- 新增代码级 `DubboEvidenceGate`，在 LLM 前验证引用完整性、领域范围及 repository/source/state/Issue/PR/Release/version/config/class/error 等显式证据。
- `RetrievalContext`、`/rag/eval` 与 SSE `evidence` 事件已输出 used chunk IDs、URL、稳定 citation、refusal reason 和 retrieval trace。
- Prompt 只接收门禁接纳的 chunks；完整检索结果仍保留在评测响应，防止污染 Recall@K/MRR 计算。
- 首次真实 SSE smoke 暴露 trace callback 装饰器吞掉新增事件；已补 `ForwardingStreamCallback.onEvidence` 并将装饰链纳入单测。
- Java 17 聚焦测试 31/31 通过，clean package 成功。
- 最终真实 SSE smoke 通过：Issue #1178 返回 `closed` 和唯一合法引用；领域外面包问题返回 `OUT_OF_SCOPE` 固定拒答。两次耗时仅为 smoke 观测，不作为实验指标。
- 阶段 5 已提交：`4b28227 feat: add citation and evidence gate`。
- 当前进入阶段 6：AI 候选评测集生成、独立证据交叉核验与冻结。

## 2026-07-15 阶段 6：候选评测集与冻结

- 确定性脚本从冻结 corpus 生成 109 条 v3 候选：配置 24、故障 15、版本 10、Issue/PR 追踪 24、跨仓库 12、无答案 24。
- 独立核验器逐条重开 raw JSONL，交叉匹配 processed 文档、公开 URL、元数据、正文摘录和 golden chunk；无答案题搜索全部 raw 记录。
- 6 条域外题因声明缺失词在语料其他上下文中出现而保留为 disputed，未进入冻结集。
- canonical v3 冻结 103 条，SHA-256 固定分割为 tune 31、test 72；61 条 review checklist 覆盖全部困难、全部无答案和其余稳定 20% 抽样。
- v1 机械有效但语义质量失败、v2 fenced-code 核验缺陷均原样保留；不得用于实验。
- v3 完整性校验通过；同一 `frozen_at` 重跑后七个核心产物的聚合 SHA-256 前后一致。
- 数据仍是“AI 构建并独立交叉核验的候选评测集”，`user_confirmed=false`，不可称人工评测集。
- 当前进入阶段 7：A–E 可重复实验 runner、10 条 smoke 和完整三次运行。

## 2026-07-15 阶段 7：实验运行器与模型服务

- 已完成 4,668 × 1,024 全量向量索引，SHA-256 为 `d974cbc345f73308389a1e253e138abac418f1cd0e385a99a9dcdab44449f37b`；构建耗时、usage token 和 corpus 哈希写入 manifest。
- 无远程模型密钥；最终固定本地回答 `qwen3:4b-instruct`、Embedding `qwen3-embedding:0.6b`、Rerank `AuditAid/Qwen3_Reranker:0.6B_Q8`。
- `sam860/qwen3-reranker` 的 chat/llama.cpp 探针给出近常量无效分数，Hugging Face 远端路径超时；失败日志均保留。
- llama.cpp 首次 E 方案 run 因 512 physical batch 无法接受 540 token 输入失败；改为 batch/ubatch 2,048 后同一样本成功。
- 新增不可覆盖的 A–E runner，保存每题完整检索、生成、引用、gate、token、原始模型事件和分阶段耗时；5 个聚焦单测与控制变量验证通过。
- 将回答与 Embedding 分别固定到 11436/11434 两个 Ollama 进程，避免交替请求驱逐模型；开发观测的 answer load 从 3.70 秒降到 0.225 秒，不作为正式性能指标。
- 下一步：提交 runner 后，以可映射的 Git SHA 执行 10 条 A–E smoke，再进行五方案各三次完整 72 条固定测试。
- 首轮 A–E smoke 均为 10/10 执行成功，但结果校验发现 C/D/E 有 4 条可回答 Issue 查询被过滤成空：字段过滤发生在全局 Top-50 截断之后。
- 已改为对全语料得分先执行字段过滤和 boost、再截断通道候选；`dev-C-fieldfix-001` 中四条精确记录均 rank 1，唯一空结果是设计的不存在 Issue。
- 旧 smoke 不删除、不覆盖；提交修复后将以 `r2` 重跑 C/D/E，再决定是否进入全量。

## 2026-07-15 阶段 7～8：完整实验与指标

- A～E 五方案在同一 72 条 frozen test、同一知识库/Answer/Embedding/Rerank/Prompt/Top-K/并发/超时下各执行 3 次，共 15 runs、1,080 条结果、0 条执行失败。
- 首轮 C/D/E smoke 的字段过滤缺陷已由 `fdfe8ee` 修复；旧 r1 与修复后 r2 均保留。
- 独立 `qwen3:4b` base 评分器 360 条中 24 条 JSON 失败且出现语义自相矛盾；失败结果与中断 retry 均保留，不用于最终汇总。
- 备用评分器使用与回答相同的 `qwen3:4b-instruct`、不同评分 prompt，360/360 成功；该非独立评分局限写入配置、manifest 和报告，等待用户复核。
- 指标脚本从 15 个原始 run 重算；连续两次 `metrics.json/csv/checklist` SHA-256 完全一致。
- 失败分析器实际选出 10 个不同错误类型；不存在“应拒答但未拒答”案例，因此未伪造该类型，改为真实的“无门禁仍误拒答”。

## 2026-07-15 最终工程验收

- OpenJDK 17 下 Maven 全量 `clean package -DskipTests` 成功，随后 9 个聚焦测试类共 35 tests 全部通过。
- Python runner 6 tests、语法编译、corpus/frozen/config/run 校验、指标重算和失败案例重建均成功。
- 最终 artifact manifest 覆盖 100 个数据/实验/报告文件，逐项 SHA-256 与字节数复核无差异。
- 工程执行部分完成；评测集 61 条 checklist 与自动评分 180 条 checklist 等待用户人工确认。

## 2026-07-15 阶段 11：品牌、文档与元数据改造

- 用户要求在透明保留上游来源和 Git 历史的前提下，将项目外观调整为 mochengqian 维护的 Dubbo 技术知识检索与故障排查实验项目。
- 新生成的任务 cwd 不是 Git 仓库；已定位到唯一 origin 匹配 `git@github.com:mochengqian/Dubbo-RAG.git` 的既有 checkout，未初始化或改写历史。
- checkout 中已有未提交的 push 证据日志、规划文件和 outputs，均视为既有用户工作并保留；本阶段提交只纳入明确的品牌改造文件。
- 已完成品牌改造前基线审计：确认 GitHub 元数据不是 fork 类型，但本地保留上游共同历史；Apache-2.0 LICENSE 存在，上游无独立 NOTICE；主要商业宣传位于 README、旧 Release 文档、前端上游链接和宣传资产。
- 已完成第一轮实现：重写 README，新增 UPSTREAM 和贡献边界；更新前端标题、favicon、登录/聊天/后台品牌与 Dubbo 示例；移除 Star 计数和上游商业入口；更新 Maven/Spring/SQL/本地部署默认名；将主调用链 prompt 改为 Dubbo 技术助手与证据不足拒答。
- 已删除 27 个无关宣传/截图资产和 2 份上游商业 Release 文档；README、前端源码与运行文档不再引用这些文件。
- 前端 `npm run build` 成功；Java 17 五模块 `clean package -DskipTests` 成功；35 个 Dubbo 检索、引用、门禁相关聚焦测试全部通过。
- 完整 Maven 测试在 local profile 下为 66 tests、9 errors、0 assertion failures、1 skipped；错误来自既有 Milvus Bean、意图树 targetNodes 和空知识库测试夹具，不是本轮品牌改造断言失败。
- PostgreSQL 临时库完整执行 schema、初始化数据和两份本地迁移成功，5 条 Dubbo 示例 seed 与空管理员头像校验通过，临时库已删除。
- `git diff --check` 通过；用户可见源码无上游商业词。历史 `evidence/` 日志仍保留审计时捕获的旧宣传原文。
- 已创建 5 个本地提交，分支领先 origin 5 个提交且未推送；GitHub Description、空 homepage 与 5 个 Topics 已通过现有 CLI 权限更新。
