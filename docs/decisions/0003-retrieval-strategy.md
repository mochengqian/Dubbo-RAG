# 0003: Dubbo 字段化检索适配

- 状态：已采纳
- 日期：2026-07-15
- 上游基准：`2c9c4734f3d452f754eb8121cff688baa578cbef`

## 决策

保留上游已有的向量召回、Elasticsearch 关键词召回、去重、RRF 融合和可选重排，不把这些能力描述为本分支从零实现。本分支在这些通用能力之上增加三个 Dubbo 领域适配点：

1. 在进入多通道检索时，以确定性解析器抽取 repository、version、config key、类名、异常、Issue/PR 编号、Release、source type 和 state。
2. 将语料的稳定元数据从 PG、Milvus 和 ES 检索后端透传到统一 `RetrievedChunk`，同时生成后端无关的 `ChunkCitation`。
3. 在 RRF 融合前执行精确字段冲突过滤和命中 boost；RRF 继续以通道名次为基础，并在最终融合分上继承领域 boost。缺失元数据的旧数据不会被无条件丢弃，但会保留在 trace 中，供证据门禁降低置信度。

## 顺序理由

字段适配放在各通道召回后、RRF 前，可以复用上游两个召回通道并在候选池截断前保住精确命中，避免在每个后端重复实现 Dubbo 规则。RRF 多通道分数乘以 `(1 + fieldBoost)`，单通道则保留字段适配后的排序；可选重排仍是最后一步。严格过滤只用于用户明确给出的 repository、source type、state、Issue/PR/Release 等约束；version、config key、类名和异常默认做 boost，避免语料元数据抽取不完整造成召回悬崖。

## 元数据契约

稳定引用字段为 `chunk_id`、`raw_id`、`source_type`、`repository`、`number`、`version`、`title`、`url`、`collected_at`、`state` 和 `release_tag`。领域匹配还读取 `config_keys`、`class_names`、`exception_names` 和 `related_release_tags`。ES 只复制这组允许字段，避免将不受控元数据无差别映射为动态字段。

## 兼容性与边界

- PG 的 JSONB、Milvus 的 JSON metadata 和 ES `_source` 被投影为相同结构。
- 旧数据缺少元数据时保留 chunk id 和文本，不伪造 URL、仓库或版本。
- 现有 ES 索引可通过 `putMapping` 增加 keyword 字段，但旧文档需要重新索引才会获得字段值。
- 查询解析是规则与正则实现，不替代语义召回；未识别出的自然语言仍由上游通用检索处理。
