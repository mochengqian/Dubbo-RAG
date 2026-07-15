# Interview guide

## Three-minute introduction

I froze and audited an upstream RAG system, then adapted it to Apache Dubbo evidence retrieval. I built a source-preserving corpus pipeline, added Dubbo field parsing and field-first retrieval, implemented structured citations and a deterministic evidence gate, froze a cross-verified candidate evaluation set, and ran five controlled schemes three times each. Every number maps to raw JSONL and a Git commit. The important boundary is that the hybrid framework is inherited, the evaluation is not yet human-reviewed, and the observed performance is local single-concurrency evidence.

## Technical follow-ups

### 1. 如何证明没有把上游能力写成个人贡献？

- 简答：冻结上游 SHA，逐方法审计并维护 upstream-vs-custom 映射。
- 深入：混合检索/RRF/rerank 框架归上游；我的边界是 Dubbo 元数据、查询解析、字段适配和证据门禁。
- 代码位置：`docs/audit/upstream-vs-custom.md`
- 实验依据：`6234d69`
- 边界：不能说从零实现混合检索框架。

### 2. 真实问答主链路是什么？

- 简答：Controller→queue→trace runner→pipeline→rewrite/intent→retrieval→prompt→LLM→SSE。
- 深入：审计打开实现并追踪调用者/被调用者，不依据类名。
- 代码位置：`docs/audit/repository-audit.md`
- 实验依据：`evidence/code-capabilities.json`
- 边界：不同 profile 的条件 Bean 会改变通道。

### 3. 为什么必须扩展 RetrievedChunk 元数据？

- 简答：上游检索边界只保留 id/text/score，无法稳定引用来源。
- 深入：存储层虽有 metadata，但 PG/Milvus/ES 映射回 RetrievedChunk 时丢失，Prompt 无法修复该结构性缺口。
- 代码位置：`docs/audit/repository-audit.md`
- 实验依据：`74a89a2`
- 边界：历史无 metadata 记录仍需门禁拒绝。

### 4. 查询解析识别哪些字段？

- 简答：repository、version、config、类/异常、error signature、Issue/PR/Release、source/state。
- 深入：解析结果用于过滤、boost 和冲突判定，并保留 trace。
- 代码位置：`DubboQueryParser`
- 实验依据：`74a89a2`
- 边界：规则解析不是通用语义理解。

### 5. 如何避免 Pixiu 被误识别成 dubbo-go？

- 简答：先识别并移除复合名 dubbo-go-pixiu，再匹配独立 dubbo-go。
- 深入：首次实验静态测试暴露子串冲突，增加边界单测。
- 代码位置：`scripts/dubbo/evaluate/run_experiment.py`
- 实验依据：`test_run_experiment.py`
- 边界：别名表仍需随仓库命名变化维护。

### 6. 为什么字段过滤要在 Top-K 前？

- 简答：否则精确 Issue 可能在全局候选截断前被丢掉。
- 深入：首轮 smoke 有 4 条答案题变空；field-first 后四条 golden raw ID 均 rank 1。
- 代码位置：`field_adapt_full`
- 实验依据：`smoke-C-r1 vs smoke-C-r2`
- 边界：全语料已评分扫描增加少量 CPU 成本。

### 7. RRF 是你实现的吗？

- 简答：框架级 RRF 属于上游；本分支做 Dubbo 字段适配和实验 runner 的受控 RRF。
- 深入：报告将 inherited 与 custom 分列。
- 代码位置：`MultiChannelRetrievalEngine`
- 实验依据：`c4fa21c`
- 边界：不能把上游作者能力归个人。

### 8. 为什么选择 Qwen3 Reranker？

- 简答：无远程密钥，AuditAid 0.6B Q8 GGUF 可由本地 llama.cpp 真正返回 relevance score。
- 深入：sam860 版本给近常量无效分数，失败证据保留后才切换。
- 代码位置：`experiments/README.md`
- 实验依据：`dev-E-retrieval-001/002`
- 边界：功能探针不是效果指标。

### 9. 重排服务为何出现 HTTP 500？

- 简答：540-token 输入超过 llama.cpp 默认 512 physical batch。
- 深入：同时把 batch 与 ubatch 固定为 2048 后通过；只改 batch 会被 ubatch 降回 512。
- 代码位置：`start_reranker_server.sh`
- 实验依据：`dev-E-retrieval-001`
- 边界：内存占用随 batch 增加。

### 10. 证据门禁不是 Prompt 吗？

- 简答：不是；它是 LLM 前的确定性代码路径。
- 深入：检查范围、metadata、repository/number/version/config 冲突和低相关，拒答时可跳过生成。
- 代码位置：`DubboEvidenceGate`
- 实验依据：`4b28227`
- 边界：阈值保守会产生误拒答。

### 11. 引用如何防止模型伪造？

- 简答：回答后校验 citation chunk_id 必须属于实际送入 Prompt 的 allow-list。
- 深入：失败时最终输出固定拒答，并保存 pre-constraint answer。
- 代码位置：`run_experiment.py`
- 实验依据：`test-E-r[1-3]`
- 边界：有效 ID 不等于语义完全支持，仍需 judge/人工复核。

### 12. 拒答原因有哪些？

- 简答：包括 out-of-scope、no evidence、metadata 缺失、仓库/编号冲突、低相关和 citation validation failed。
- 深入：每条 E 结果保存 refusal_reason 与 retrieval_trace。
- 代码位置：`DubboEvidenceGate`
- 实验依据：`test-E-r1/results.jsonl`
- 边界：拒答 taxonomy 不是事实正确性的充分条件。

### 13. 如何处理跨仓库相同编号？

- 简答：显式 repository 过滤；未指定 repository 且同编号命中多个仓库时拒答为歧义。
- 深入：编号必须与 source_type 一起匹配。
- 代码位置：`evidence_gate`
- 实验依据：`test_run_experiment.py`
- 边界：用户未提供仓库时无法自动猜测。

### 14. 语料为什么不是全量 GitHub？

- 简答：两天与 API 预算约束下，每仓库取最近 40 Issue + 40 PR，Release 全量。
- 深入：截断条件、规模估计、偏差和 quota 都写入 manifest。
- 代码位置：`datasets/manifests`
- 实验依据：`4136c20`
- 边界：不能声称覆盖全部历史。

### 15. 如何清洗评论？

- 简答：去机器人状态、+1/same issue、短非技术评论，保留根因/修复/版本判断。
- 深入：每类过滤计数由脚本产生且 raw 评论仍保留。
- 代码位置：`scripts/dubbo/clean`
- 实验依据：`datasets/statistics`
- 边界：启发式可能漏掉简短但有价值的维护者评论。

### 16. 为何 raw 层保留 JWT？

- 简答：raw 层保持来源真实性，processed 层对示例 token 做占位符脱敏。
- 深入：检测到 4 处重复示例 JWT 后重建 processed/chunk hash。
- 代码位置：`clean pipeline`
- 实验依据：`4136c20`
- 边界：公开示例也不应进入生成上下文。

### 17. 数据可复现如何证明？

- 简答：manifest 固定 source commit、窗口、hash、数量和生成时间。
- 深入：下游重跑后核心文件 SHA-256 一致。
- 代码位置：`datasets/manifests`
- 实验依据：`pipeline invariant logs`
- 边界：GitHub 上游未来变化不影响冻结快照。

### 18. 评测集为什么不能叫人工？

- 简答：候选由 AI/确定性模板生成并由独立程序回开证据交叉验证，用户尚未审核。
- 深入：manifest 明确 user_confirmed=false。
- 代码位置：`0004-evaluation-protocol.md`
- 实验依据：`6d5013e`
- 边界：交叉验证证明来源，不证明人类认可。

### 19. v1 评测集为什么废弃？

- 简答：把许可证 2.0、IP/依赖版本误当 Dubbo 行为差异。
- 深入：失败版本完整归档而不是删除困难题。
- 代码位置：`datasets/evaluation/archive/v1`
- 实验依据：`0004-evaluation-protocol.md`
- 边界：机械字段有效不等于语义有效。

### 20. v2 为什么废弃？

- 简答：核验器删除 fenced code，误拒绝 YAML/properties 配置证据。
- 深入：v3 保留代码内容、仅移除围栏。
- 代码位置：`datasets/evaluation/v2`
- 实验依据：`verify_and_freeze.py`
- 边界：Markdown 规范化必须面向领域证据。

### 21. 冻结后如何防止数据泄漏？

- 简答：tune/test 独立，test hash 固定，golden 不根据系统输出改。
- 深入：A–E 只读 frozen/test.jsonl。
- 代码位置：`datasets/evaluation/v3/frozen`
- 实验依据：`run manifests`
- 边界：用户审核只能标注，不应改本轮 golden。

### 22. A 方案是什么？

- 简答：仅向量，不改写、不重排。
- 深入：使用同一 embedding、answer、Prompt、Top-K。
- 代码位置：`A-vector.json`
- 实验依据：`test-A-r[1-3]`
- 边界：不是上游默认全功能配置。

### 23. B 方案是什么？

- 简答：纯 BM25 关键词。
- 深入：同一 corpus/test/answer Prompt，embedding 配置保留但不调用。
- 代码位置：`B-keyword.json`
- 实验依据：`test-B-r[1-3]`
- 边界：本地 BM25 tokenizer 是实验实现。

### 24. C 方案增加什么？

- 简答：向量+BM25+Dubbo field-first 适配+RRF。
- 深入：字段过滤在通道截断前，随后融合。
- 代码位置：`C-hybrid.json`
- 实验依据：`test-C-r[1-3]`
- 边界：不含 rerank/gate。

### 25. D 方案增加什么？

- 简答：在 C 上增加固定 Qwen3 rerank。
- 深入：最多 20 候选送重排，保留 Top-10。
- 代码位置：`D-hybrid-rerank.json`
- 实验依据：`test-D-r[1-3]`
- 边界：重排提高效果与耗时都需看实测。

### 26. E 方案增加什么？

- 简答：在 D 上增加 citation allow-list、evidence gate 和固定拒答。
- 深入：检索结果仍完整保存，生成上下文只用 gate 接纳证据。
- 代码位置：`E-evidence-gate.json`
- 实验依据：`test-E-r[1-3]`
- 边界：保守 gate 可能误拒答。

### 27. 如何保证控制变量？

- 简答：脚本比较模型、Prompt、Top-K、候选数、timeout、concurrency 等字段。
- 深入：五配置开关以外的控制字段必须相同。
- 代码位置：`validate_experiment_configs.py`
- 实验依据：`run-validation.json`
- 边界：不同方案算法开关本身是自变量。

### 28. 为什么每组跑三次？

- 简答：效果输出确定，性能仍有运行方差。
- 深入：报告 mean/min/max/population stddev。
- 代码位置：`compute_metrics.py`
- 实验依据：`15 manifests`
- 边界：三次不足以做严谨容量结论。

### 29. Recall@K 分母是什么？

- 简答：61 条有答案 test；11 条拒答题不进入 Recall/MRR。
- 深入：golden raw/chunk 任一命中即记相关。
- 代码位置：`compute_metrics.py`
- 实验依据：`metrics.json`
- 边界：golden 集是 bounded evidence，不是所有可能相关文档。

### 30. Top3 无关比例怎么定义？

- 简答：严格按 3×61 槽位，非 golden 或缺失都算无关。
- 深入：避免少返回候选反而虚假降低无关率。
- 代码位置：`compute_metrics.py`
- 实验依据：`metrics definitions`
- 边界：严格指标可能把合理非-golden 证据算无关。

### 31. 引用准确率怎么计算？

- 简答：规则版要求 cited chunk 属于 golden；另有 judge citation support。
- 深入：同时报告 allow-list validity、strict golden accuracy、completeness。
- 代码位置：`compute_metrics.py`
- 实验依据：`metrics.json`
- 边界：自动 judge 待人工复核。

### 32. judge 为什么最终没有与回答模型分离？

- 简答：独立 qwen3:4b judge 输出重复、自相矛盾或截断，因此回退同一 instruct 模型。
- 深入：失败 v1 与 retry1 原样保留；最终分数必须标 same-model automatic judge。
- 代码位置：`judge_answers.py`
- 实验依据：`qwen3-4b-test-v1 vs fallback-v2`
- 边界：同模型自评存在明显偏差，必须人工复核。

### 33. 自动 judge 有什么局限？

- 简答：不是人工事实裁决，可能受 golden/rubric 和模型偏差影响。
- 深入：全部 hard/refusal 加稳定抽样进入待审核 checklist。
- 代码位置：`judge-review-checklist.csv`
- 实验依据：`metrics.json`
- 边界：未审核前必须标自动评分。

### 34. TTFT 如何记录？

- 简答：流式 Ollama 首个非空 content 包的本地时钟差。
- 深入：同时保存 raw final event 的 prompt/eval duration 和 token。
- 代码位置：`stream_answer`
- 实验依据：`test runs`
- 边界：不包含网络公网时延。

### 35. 成本为何是 0？

- 简答：所有模型本地运行，没有计费 API 调用。
- 深入：每行 billed_cost_usd=0，电费明确未估。
- 代码位置：`run_experiment.py`
- 实验依据：`metrics.json`
- 边界：不能说计算没有资源成本。

### 36. 模型进程为何隔离？

- 简答：单 Ollama 进程交替 embedding/answer 会驱逐模型。
- 深入：11434 固定 embedding、11436 固定 answer/judge，开发观测 load 明显下降。
- 代码位置：`start_answer_server.sh`
- 实验依据：`dev-A-answer runs`
- 边界：开发观测不作为正式性能结论。

### 37. smoke 发现了什么关键 bug？

- 简答：field-after-truncation 让 4 条精确 Issue 变成空结果。
- 深入：旧 r1 保留，修复后 r2 重跑。
- 代码位置：`experiments/README.md`
- 实验依据：`fdfe8ee`
- 边界：这证明 smoke 要看结果而非只看 exit 0。

### 38. 失败案例是否只挑修好的？

- 简答：否，至少 10 类且多数未修复。
- 深入：包含数据缺失、漏召回、误召回、重排、幻觉、错拒答等。
- 代码位置：`failure-cases.md`
- 实验依据：`failure-cases.json`
- 边界：自动分类仍需用户复核。

### 39. 最小运行时依赖是什么？

- 简答：JDK17、PostgreSQL/pgvector、Redis、MinIO、Ollama。
- 深入：本地 profile 避免非必要 MCP/RocketMQ 路径。
- 代码位置：`infra/docker-compose.local.yml`
- 实验依据：`fb696ce`
- 边界：UI 异步文档路径仍需要 RocketMQ。

### 40. 为什么 JDK25 构建失败？

- 简答：上游目标 Java17，JDK25 下 Lombok 注解处理未按预期生效。
- 深入：切到 OpenJDK17 后 clean package 成功。
- 代码位置：`runtime-audit.md`
- 实验依据：`build logs`
- 边界：没有宣称修复所有 JDK25 兼容性。

### 41. 真实 RAG 首次失败是什么？

- 简答：会话标题超 varchar(128)，不是向量检索失败。
- 深入：增加确定性截断并补 4 个单测后真实 SSE 成功。
- 代码位置：`ConversationTitleGenerator`
- 实验依据：`fb696ce`
- 边界：这是运行时复现修复，不是 Dubbo 检索核心贡献。

### 42. RocketMQ 为什么未进入最小实验？

- 简答：同步实验 runner直接读取 frozen corpus，不走 UI 异步分块。
- 深入：审计仍确认 RocketMQ 是上传分块主链路依赖。
- 代码位置：`repository-audit.md`
- 实验依据：`runtime decision`
- 边界：不能说项目完全不需要 RocketMQ。

### 43. ES 是否启用？

- 简答：上游支持 ES keyword channel，但本地 A–E 使用可复现内存 BM25。
- 深入：这是为了冻结版本和减少外部漂移。
- 代码位置：`repository-audit.md`
- 实验依据：`B/C/D/E configs`
- 边界：不能把实验 BM25 等同于生产 ES 性能。

### 44. 向量索引如何证明完整？

- 简答：shape 4,668×1,024，顺序与 chunks.jsonl 一致并有 SHA。
- 深入：manifest 记录 corpus hash、usage tokens 和构建耗时。
- 代码位置：`build_experiment_index.py`
- 实验依据：`experiments/index/manifest.json`
- 边界：NPZ 是实验索引，不是线上向量库容量验证。

### 45. 结构化 citation 包含什么？

- 简答：chunk/raw/source/repository/number/version/title/url/collected_at。
- 深入：每个检索 hit 和 SSE evidence 事件保留。
- 代码位置：`ChunkCitation`
- 实验依据：`4b28227`
- 边界：部分源本身没有 version/number 时允许 null。

### 46. 如何处理低相关域外问题？

- 简答：domain_scope 和 lexical coverage 等规则拒答。
- 深入：面包问题真实 SSE 返回 OUT_OF_SCOPE。
- 代码位置：`DubboEvidenceGate`
- 实验依据：`evidence-gate-smoke`
- 边界：规则不能覆盖所有隐式域外问题。

### 47. 如何现场演示？

- 简答：演示配置键、Issue #1178、跨仓库问题和域外拒答。
- 深入：同时展示 SSE evidence 与对应公开 URL/原始 JSONL。
- 代码位置：`reports/interview.md`
- 实验依据：`runtime evidence`
- 边界：演示是功能证明，不是统计结果。

### 48. 哪些内容绝不能写简历？

- 简答：企业级、生产高并发、高可用、线上用户或虚构提升。
- 深入：evidence map 对无代码/实验声明标 prohibited。
- 代码位置：`reports/evidence-map.md`
- 实验依据：`user constraints`
- 边界：只写本地可复现实验与代码事实。

### 49. 为什么保留失败 run？

- 简答：防止只展示成功结果和调参后覆盖。
- 深入：run 目录不可覆盖，dev/smoke 失败均入 Git。
- 代码位置：`run_experiment.py`
- 实验依据：`experiments/runs/dev-*`
- 边界：开发 run 不进入正式汇总。

### 50. 如何验证汇总可重算？

- 简答：compute_metrics 只读 raw results 与 raw judge JSONL。
- 深入：CSV/JSON 都由同一脚本生成，run hash 先校验。
- 代码位置：`compute_metrics.py`
- 实验依据：`metrics.json`
- 边界：改脚本会产生新 commit，旧汇总仍可按旧 commit 重算。

### 51. 项目当前最大的未完成项？

- 简答：用户尚未审核评测与 judge checklist。
- 深入：代码、数据和实验完成不等于人工认可。
- 代码位置：`review-checklist.csv`
- 实验依据：`evidence-map.md`
- 边界：审核前简历数字必须标注自动候选评测。

## Truthfulness pressure test

- 能否在 30 秒内打开任一指标对应的 raw JSONL？
- 能否指出上游 RRF 与本分支 field adapter 的不同 commit？
- 能否解释为什么 user_confirmed=false？
- 能否展示失败 run 而不是只展示最终结果？
- 能否说明本地延迟为何不是生产容量数据？

## Live demo questions

1. `dubbo.protocol.port` 如何配置？
2. apache/dubbo-admin Issue #1178 的状态是什么？
3. dubbo-go 与 dubbo-go-pixiu 的关系证据来自哪里？
4. 一个不存在的 Issue 应如何拒答？
5. 面包配方为何返回 OUT_OF_SCOPE？

## Still unproven

- 生产流量、高并发、可用性和线上用户价值。
- 人工评测一致性。
- 超出冻结时间窗口的完整 GitHub 历史覆盖。
- 云模型或不同硬件上的效果/成本。

## Minimum owner tasks

1. 审核 `datasets/evaluation/v3/review-checklist.csv`。
2. 审核 `experiments/summaries/judge-review-checklist.csv`。
3. 现场复跑至少一个 E 查询并确认公开引用。
4. 只从 `reports/evidence-map.md` 中 allowed/conditional 条目选择简历表述。
