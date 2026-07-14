# 0002：Dubbo 语料边界与元数据模型

- 状态：已接受
- 日期：2026-07-15（Asia/Shanghai）
- 上游基准：`2c9c4734f3d452f754eb8121cff688baa578cbef`

## 决策

官方文档从 `apache/dubbo-website` 的冻结 commit 采集，仅包含中英文 `content/*/overview/mannual` 下的 Dubbo Go、Java 配置和 FAQ 文档。代码仓库从 `apache/dubbo-go`、`apache/dubbo-go-pixiu` 和 `apache/dubbo-admin` 的实际默认分支冻结 commit 采集 README、CHANGELOG、docs/doc、release 与必要配置目录。首次 Git sparse clone 因网络接收超时失败，实际成功路径为 GitHub Tree API 冻结文件列表、再用认证 Blob API 并发下载所选文本；每条保留 Git blob SHA。

GitHub 结构化数据对每个代码仓库按 `UPDATED_AT DESC` 取最近 40 条 Issue 和 40 条 PR，并取全部 Release（当前单仓库最多 44 条，低于 100 条查询上限）。每条 Issue/PR 最多保留 API 返回的前 20 条评论供清洗器判断。

## 截断与偏差

- 总规模为 2,011 个 Issue、3,824 个 PR 和 64 个 Release，两天内全量评论会扩大 API 调用、清洗和人工抽查成本。
- 近期窗口会偏向活跃和尚未完全沉淀的问题，不能代表历史分布。
- 评论前 20 条可能遗漏长讨论尾部的维护者结论；manifest 会保留 `totalCount` 以标记被截断记录。
- 语料用于建立可重复基线，不宣称是 Apache Dubbo 历史全量知识库。

## 原始与处理模型

原始记录统一保留 `source_type`、`repository`、`source_id`、`number`、`title`、`body`、`comments`、`state`、`labels`、`author`、全部时间字段、`milestone`、`release_tag`、`url`、`collected_at` 和 `upstream_commit_or_version`。GitHub GraphQL 原始响应与标准化原始 JSONL 同时保留。

清洗记录额外保留评论筛选原因、Issue/PR/Release 关联、规范化版本、Dubbo 配置键、Java/Go 类名和异常签名。Chunk 继承所有可引用元数据，`chunk_id` 由 `raw_id + chunk index + content` 的 SHA-256 稳定生成。
