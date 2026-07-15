# Project status

| 阶段 | 状态 | 证据位置 | 阻塞 |
| -- | -- | ---- | -- |
| 环境检测、上游冻结与事实审计 | 已完成 | `evidence/environment/`、`docs/audit/`、`evidence/code-capabilities.json`、commit `6234d69` | 无 |
| 最小可运行环境与真实 RAG 请求 | 已完成 | `infra/`、`evidence/runtime/`、commit `fb696ce` | 无 |
| Dubbo 数据采集、清洗、分块与导入 | 已完成 | `datasets/`、`datasets/manifests/`、commit `4136c20` | 全量历史未采集；截断已记录 |
| Dubbo 元数据、查询解析与字段化检索 | 已完成 | commits `74a89a2`、`c4fa21c`、`fdfe8ee`；对应测试与 smoke runs | 无 |
| 结构化引用、证据门禁与拒答 | 已完成 | commit `4b28227`、真实 SSE 证据、`test-E-r[1-3]` | 无 |
| 候选评测集生成、交叉核验与冻结 | 等待用户人工确认 | commit `6d5013e`、`datasets/evaluation/v3/`、manifest SHA-256 `1fc819e…` | 用户需审核 61 条 dataset checklist |
| A～E smoke 与 15 次完整实验 | 已完成 | commits `8c075d6`、`fdfe8ee`、`da5dfe4`；`experiments/runs/`、`run-validation.json` | 无 |
| 指标重算与 10 类失败案例 | 已完成 | `experiments/summaries/`、`reports/experiment-report.md`、`reports/failure-cases.md` | 自动答案评分非独立，需人工复核 |
| 证据映射、简历与 51 个技术追问 | 已完成 | `reports/evidence-map.md`、`reports/resume.md`、`reports/interview.md` | 数字化答案质量声明须带自动评分限定 |
| 最终人工验收 | 等待用户人工确认 | 两份 review checklist 与 `reports/interview.md` 的 Minimum owner tasks | 用户审核尚未执行 |

当前工程产物满足构建、运行、真实数据、固定测试、A～E 三次实验、原始结果、可重算汇总和失败分析要求。评测集只能称为“AI 构建并独立交叉核验的候选评测集”；同模型自动评分只能作为待复核证据。
