# Resume material

## One-page version

**Apache Dubbo domain RAG — execution engineer**

- 面向 Dubbo 配置、故障、版本和 Issue/PR 追踪场景，构建可复现数据流水线，实际采集 1,048 条 raw 记录，清洗为 1,047 条文档并生成 4,668 个可回链 chunk；保留限窗、过滤原因、SHA-256 与原始 API 响应。
- 在上游已有向量/关键词/RRF/rerank 框架上新增 Dubbo repository/version/config/异常/编号解析、字段过滤与 boost；固定 72 条 test、同模型三次运行中，A→E Recall@3 从 `0.2623` 到 `0.9016`（绝对变化 `0.6393`）。
- 新增结构化引用、证据门禁与拒答 trace；D→E 的严格引用准确率从 `0.7442` 到 `0.8351`（绝对变化 `0.0909`），同时有答案问题误拒答率从 `0.0820` 升至 `0.2951`，原样保留该副作用与失败案例。
- 建立 A～E 五方案、每组 3 次的固定测试流程，落盘 15 个 run / 1,080 条原始结果，并由脚本重算检索、引用、拒答、自动 judge 与 P50/P95 指标。

说明：评测集是“AI 构建并独立交叉核验的候选评测集”；独立 `qwen3:4b` judge 尝试失败后，自动答案评分回退为回答模型 `qwen3:4b-instruct` 的不同评分 Prompt，等待用户 checklist 复核，不能描述为人工评测。

## Detailed version

业务问题：通用 RAG 难以可靠处理 Dubbo 的跨仓库编号冲突、版本/配置精确约束和证据不足场景。

我的改造：冻结上游 SHA 后审计真实主链路；采集官方文档与三个 Apache 仓库的 README/docs/Issue/PR/Release；扩展检索元数据、Dubbo 查询解析和 field-first 混合召回；增加结构化 citation、冲突检测、低证据拒答与完整 retrieval trace；建立冻结候选集和 A–E 控制实验。

可核验结果：语料 1,048 raw / 1,047 cleaned / 4,668 chunks；候选评测 103 条（31 tune / 72 test）；15 次完整 run、1,080 条原始结果、运行结构校验错误 0。效果与性能数字见 `reports/experiment-report.md`，边界与失败见 `reports/failure-cases.md`。
