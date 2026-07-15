#!/usr/bin/env python3
"""Generate evidence-backed experiment, resume, interview and evidence-map reports."""

from __future__ import annotations

import json
import pathlib
import subprocess


SUMMARY = pathlib.Path("experiments/summaries/metrics.json")
REPORTS = pathlib.Path("reports")


def fmt(value) -> str:
    if value is None:
        return "N/A"
    if isinstance(value, float):
        return f"{value:.4f}"
    return str(value)


def metric(summary: dict, scheme: str, name: str, stat: str = "mean"):
    return summary["scheme_summary"].get(scheme, {}).get(name, {}).get(stat)


def span(summary: dict, scheme: str, name: str) -> str:
    values = summary["scheme_summary"].get(scheme, {}).get(name)
    if not values:
        return "N/A"
    return f"{fmt(values['mean'])} / {fmt(values['min'])} / {fmt(values['max'])} / {fmt(values['standard_deviation'])}"


def experiment_report(summary: dict) -> str:
    retrieval_rows = []
    answer_rows = []
    for scheme in "ABCDE":
        retrieval_rows.append(
            f"| {scheme} | {fmt(metric(summary, scheme, 'retrieval_recall_at_1'))} | {fmt(metric(summary, scheme, 'retrieval_recall_at_3'))} | "
            f"{fmt(metric(summary, scheme, 'retrieval_mrr'))} | {fmt(metric(summary, scheme, 'top3_irrelevant_document_ratio'))} | "
            f"{fmt(metric(summary, scheme, 'correct_issue_pr_hit_rate'))} |"
        )
        answer_rows.append(
            f"| {scheme} | {fmt(metric(summary, scheme, 'answer_faithfulness'))} | {fmt(metric(summary, scheme, 'answer_relevance'))} | "
            f"{fmt(metric(summary, scheme, 'citation_accuracy_strict_golden'))} | {fmt(metric(summary, scheme, 'citation_completeness_strict_golden'))} | "
            f"{fmt(metric(summary, scheme, 'citation_support_judge'))} | {fmt(metric(summary, scheme, 'correct_refusal_rate'))} | "
            f"{fmt(metric(summary, scheme, 'false_refusal_rate'))} | {fmt(metric(summary, scheme, 'factual_error_rate'))} |"
        )
    latency_rows = []
    for scheme in "ABCDE":
        latency_rows.append(
            f"| {scheme} | {fmt(metric(summary, scheme, 'retrieval_latency_ms.average'))} | {fmt(metric(summary, scheme, 'retrieval_latency_ms.p95'))} | "
            f"{fmt(metric(summary, scheme, 'rerank_latency_ms.average'))} | {fmt(metric(summary, scheme, 'time_to_first_token_ms.p50'))} | "
            f"{fmt(metric(summary, scheme, 'record_total_latency_ms.p95'))} | {fmt(metric(summary, scheme, 'input_tokens_total'))} | {fmt(metric(summary, scheme, 'output_tokens_total'))} |"
        )
    answerable = int(metric(summary, "A", "answerable_count"))
    unanswerable = int(metric(summary, "A", "unanswerable_count"))
    delta_recall3 = metric(summary, "E", "retrieval_recall_at_3") - metric(summary, "A", "retrieval_recall_at_3")
    delta_citation = metric(summary, "E", "citation_accuracy_strict_golden") - metric(summary, "D", "citation_accuracy_strict_golden")
    delta_false_refusal = metric(summary, "E", "false_refusal_rate") - metric(summary, "D", "false_refusal_rate")
    return f"""# Experiment report

## Scope and reproducibility

- Frozen upstream: `2c9c4734f3d452f754eb8121cff688baa578cbef`.
- Frozen test: 72 rows (`8ebccd2ad67e310eee9a58763b6ffa95ac4c7e63e70c303c24683f7930d1f1b7`), of which {answerable} are answerable and {unanswerable} permit refusal.
- Corpus: 4,668 chunks (`4af9251a09977753d9ce4d19dc49307a1938afa5a1ad628decb07ffbbb144ecf`).
- A–E: three complete runs each, 15 runs and 1,080 raw result rows; `experiments/summaries/run-validation.json` reports zero structural errors.
- Answer model: Ollama `qwen3:4b-instruct` artifact `0edcdef34593`; embedding: `qwen3-embedding:0.6b` artifact `ac6da0dfba84`; reranker: `AuditAid/Qwen3_Reranker:0.6B_Q8` blob `22c9979…`. The attempted distinct `qwen3:4b` judge was unreliable; final automatic scoring falls back to the same `qwen3:4b-instruct` model with a grading prompt.
- Local billed API cost is USD 0. Electricity is not estimated. The automatic judge checklist remains pending user review.

## A–E definitions

- A: vector only; no rewrite or rerank.
- B: BM25 keyword only.
- C: keyword + vector + Dubbo field adaptation + RRF.
- D: C + Qwen3 rerank.
- E: D + structured citations + deterministic evidence gate/refusal.

## Retrieval effectiveness (three-run mean)

| Scheme | Recall@1 | Recall@3 | MRR | Top3 irrelevant | Correct Issue/PR hit |
|---|---:|---:|---:|---:|---:|
{chr(10).join(retrieval_rows)}

Recall/MRR and Top3 irrelevant ratio exclude the {unanswerable} refusal questions. Top3 irrelevant uses a strict `3 × {answerable}` denominator; a missing slot or non-golden document is irrelevant. Correct Issue/PR hit has 18 answerable tracking questions per run.

## Answer, citation and refusal effectiveness (three-run mean)

| Scheme | Faithfulness | Relevance | Strict citation accuracy | Strict citation completeness | Judge citation support | Correct refusal | False refusal | Factual error |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(answer_rows)}

Faithfulness, relevance, judge citation support and factual error are same-model `qwen3:4b-instruct` automatic judgments, not human ratings. Strict citation accuracy/completeness, refusal rates and retrieval metrics are deterministic rules over frozen evidence. Plausible non-golden evidence is counted as non-golden by the strict citation metrics.

Observed absolute changes (not percentage claims): E Recall@3 minus A Recall@3 = `{delta_recall3:.4f}`; E strict citation accuracy minus D = `{delta_citation:.4f}`. The evidence gate also increased false refusals: E minus D = `{delta_false_refusal:.4f}`. Formula: `after - before`, n=72 per run (retrieval denominator {answerable}), three repetitions, same machine and model controls.

## Performance and token observations (three-run mean)

| Scheme | Retrieval avg ms | Retrieval P95 ms | Rerank avg ms | TTFT P50 ms | Record P95 ms | Input tokens/run | Output tokens/run |
|---|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(latency_rows)}

Latency is local single-concurrency observation on macOS arm64 (Apple M5, 16 GiB), not a capacity or production benchmark. E can have fewer model calls because deterministic gate refusals skip generation.

Each metric's `mean / min / max / population standard deviation` is stored in `experiments/summaries/metrics.json` and flattened in `metrics.csv`. Key reproducibility rows are:

| Scheme | Recall@1 mean/min/max/std | Record latency average mean/min/max/std |
|---|---|---|
{chr(10).join(f'| {scheme} | {span(summary, scheme, "retrieval_recall_at_1")} | {span(summary, scheme, "record_total_latency_ms.average")} |' for scheme in 'ABCDE')}

## Raw evidence and limitations

- Raw runs: `experiments/runs/test-[A-E]-r[1-3]/results.jsonl`.
- Failed distinct-judge raw output: `experiments/judging/qwen3-4b-test-v1/results.jsonl` and interrupted `qwen3-4b-test-v1-retry1`. Reportable fallback judge raw output: `experiments/judging/qwen3-4b-instruct-fallback-v2/results.jsonl`.
- Recomputed metrics: `experiments/summaries/metrics.json` and `.csv`.
- Failure analysis: `reports/failure-cases.md` and `experiments/summaries/failure-cases.json`.
- Human review remains pending for `experiments/summaries/judge-review-checklist.csv` and the evaluation dataset checklist.
"""


def evidence_map(evidence_commit: str) -> str:
    return f"""# Evidence map

`user_confirmed` remains false for candidate evaluation and automatic judge review. A claim marked “conditional” may be used only with that qualification.

| Candidate claim | Upstream baseline | Custom code / commit | Test or validation | Data / run evidence | User confirmed | Resume status |
|---|---|---|---|---|---|---|
| Audited upstream main chain and separated inherited capabilities | `2c9c473…` | `docs/audit/*`, `6234d69` | `evidence/code-capabilities.json` | repository/runtime audit logs | n/a | allowed |
| Built reproducible local runtime and completed real RAG request | `2c9c473…` | local profile/runtime scripts, `fb696ce` | Java tests + SSE smoke | `evidence/runtime/*` | n/a | allowed as local smoke |
| Built Dubbo corpus pipeline | `2c9c473…` | `scripts/dubbo/collect|clean|chunk`, `4136c20` | invariants and rerun hashes | 1,048 raw / 1,047 clean / 4,668 chunks | n/a | allowed |
| Added Dubbo metadata and query parser | `2c9c473…` | parser/model/storage changes, `74a89a2` | focused Java tests | metadata import manifest | n/a | allowed |
| Adapted inherited hybrid retrieval to Dubbo fields | `2c9c473…` | field adapter, `c4fa21c`; experiment fix `fdfe8ee` | Java/Python tests and before/after smoke | `smoke-C-r1`, `smoke-C-r2` | n/a | allowed; do not claim hybrid framework from scratch |
| Added structured citations and evidence gate | `2c9c473…` | `4b28227` | 31 Java tests + real SSE allow/refuse smoke | SSE traces and E raw runs | n/a | allowed |
| Froze AI-built, cross-verified candidate evaluation set | `2c9c473…` | `6d5013e` | `validate_frozen.py` | 103 total, 31 tune, 72 test | no | conditional; never call human evaluation |
| Ran A–E three times on fixed test | `2c9c473…` | runner `8c075d6`, fix `fdfe8ee` | `validate_runs.py` | 15 runs / 1,080 rows, evidence commit `{evidence_commit}` | no | allowed with exact protocol |
| Reported answer-quality scores | `2c9c473…` | judge/report scripts, evidence commit `{evidence_commit}` | judge schema + review checklist | 360 raw fallback judgments mapped to 1,080 rows; distinct judge failure retained | no | conditional: label automatic same-model judge |
| Enterprise/production/high-concurrency outcome | none | none | none | none | no | prohibited |
"""


def resume(summary: dict) -> str:
    recall_a = metric(summary, "A", "retrieval_recall_at_3")
    recall_e = metric(summary, "E", "retrieval_recall_at_3")
    citation_d = metric(summary, "D", "citation_accuracy_strict_golden")
    citation_e = metric(summary, "E", "citation_accuracy_strict_golden")
    false_refusal_d = metric(summary, "D", "false_refusal_rate")
    false_refusal_e = metric(summary, "E", "false_refusal_rate")
    return f"""# Resume material

## One-page version

**Apache Dubbo domain RAG — execution engineer**

- 面向 Dubbo 配置、故障、版本和 Issue/PR 追踪场景，构建可复现数据流水线，实际采集 1,048 条 raw 记录，清洗为 1,047 条文档并生成 4,668 个可回链 chunk；保留限窗、过滤原因、SHA-256 与原始 API 响应。
- 在上游已有向量/关键词/RRF/rerank 框架上新增 Dubbo repository/version/config/异常/编号解析、字段过滤与 boost；固定 72 条 test、同模型三次运行中，A→E Recall@3 从 `{recall_a:.4f}` 到 `{recall_e:.4f}`（绝对变化 `{recall_e-recall_a:.4f}`）。
- 新增结构化引用、证据门禁与拒答 trace；D→E 的严格引用准确率从 `{citation_d:.4f}` 到 `{citation_e:.4f}`（绝对变化 `{citation_e-citation_d:.4f}`），同时有答案问题误拒答率从 `{false_refusal_d:.4f}` 升至 `{false_refusal_e:.4f}`，原样保留该副作用与失败案例。
- 建立 A～E 五方案、每组 3 次的固定测试流程，落盘 15 个 run / 1,080 条原始结果，并由脚本重算检索、引用、拒答、自动 judge 与 P50/P95 指标。

说明：评测集是“AI 构建并独立交叉核验的候选评测集”；独立 `qwen3:4b` judge 尝试失败后，自动答案评分回退为回答模型 `qwen3:4b-instruct` 的不同评分 Prompt，等待用户 checklist 复核，不能描述为人工评测。

## Detailed version

业务问题：通用 RAG 难以可靠处理 Dubbo 的跨仓库编号冲突、版本/配置精确约束和证据不足场景。

我的改造：冻结上游 SHA 后审计真实主链路；采集官方文档与三个 Apache 仓库的 README/docs/Issue/PR/Release；扩展检索元数据、Dubbo 查询解析和 field-first 混合召回；增加结构化 citation、冲突检测、低证据拒答与完整 retrieval trace；建立冻结候选集和 A–E 控制实验。

可核验结果：语料 1,048 raw / 1,047 cleaned / 4,668 chunks；候选评测 103 条（31 tune / 72 test）；15 次完整 run、1,080 条原始结果、运行结构校验错误 0。效果与性能数字见 `reports/experiment-report.md`，边界与失败见 `reports/failure-cases.md`。
"""


INTERVIEW_ITEMS = [
    ("如何证明没有把上游能力写成个人贡献？", "冻结上游 SHA，逐方法审计并维护 upstream-vs-custom 映射。", "混合检索/RRF/rerank 框架归上游；我的边界是 Dubbo 元数据、查询解析、字段适配和证据门禁。", "docs/audit/upstream-vs-custom.md", "6234d69", "不能说从零实现混合检索框架。"),
    ("真实问答主链路是什么？", "Controller→queue→trace runner→pipeline→rewrite/intent→retrieval→prompt→LLM→SSE。", "审计打开实现并追踪调用者/被调用者，不依据类名。", "docs/audit/repository-audit.md", "evidence/code-capabilities.json", "不同 profile 的条件 Bean 会改变通道。"),
    ("为什么必须扩展 RetrievedChunk 元数据？", "上游检索边界只保留 id/text/score，无法稳定引用来源。", "存储层虽有 metadata，但 PG/Milvus/ES 映射回 RetrievedChunk 时丢失，Prompt 无法修复该结构性缺口。", "docs/audit/repository-audit.md", "74a89a2", "历史无 metadata 记录仍需门禁拒绝。"),
    ("查询解析识别哪些字段？", "repository、version、config、类/异常、error signature、Issue/PR/Release、source/state。", "解析结果用于过滤、boost 和冲突判定，并保留 trace。", "DubboQueryParser", "74a89a2", "规则解析不是通用语义理解。"),
    ("如何避免 Pixiu 被误识别成 dubbo-go？", "先识别并移除复合名 dubbo-go-pixiu，再匹配独立 dubbo-go。", "首次实验静态测试暴露子串冲突，增加边界单测。", "scripts/dubbo/evaluate/run_experiment.py", "test_run_experiment.py", "别名表仍需随仓库命名变化维护。"),
    ("为什么字段过滤要在 Top-K 前？", "否则精确 Issue 可能在全局候选截断前被丢掉。", "首轮 smoke 有 4 条答案题变空；field-first 后四条 golden raw ID 均 rank 1。", "field_adapt_full", "smoke-C-r1 vs smoke-C-r2", "全语料已评分扫描增加少量 CPU 成本。"),
    ("RRF 是你实现的吗？", "框架级 RRF 属于上游；本分支做 Dubbo 字段适配和实验 runner 的受控 RRF。", "报告将 inherited 与 custom 分列。", "MultiChannelRetrievalEngine", "c4fa21c", "不能把上游作者能力归个人。"),
    ("为什么选择 Qwen3 Reranker？", "无远程密钥，AuditAid 0.6B Q8 GGUF 可由本地 llama.cpp 真正返回 relevance score。", "sam860 版本给近常量无效分数，失败证据保留后才切换。", "experiments/README.md", "dev-E-retrieval-001/002", "功能探针不是效果指标。"),
    ("重排服务为何出现 HTTP 500？", "540-token 输入超过 llama.cpp 默认 512 physical batch。", "同时把 batch 与 ubatch 固定为 2048 后通过；只改 batch 会被 ubatch 降回 512。", "start_reranker_server.sh", "dev-E-retrieval-001", "内存占用随 batch 增加。"),
    ("证据门禁不是 Prompt 吗？", "不是；它是 LLM 前的确定性代码路径。", "检查范围、metadata、repository/number/version/config 冲突和低相关，拒答时可跳过生成。", "DubboEvidenceGate", "4b28227", "阈值保守会产生误拒答。"),
    ("引用如何防止模型伪造？", "回答后校验 citation chunk_id 必须属于实际送入 Prompt 的 allow-list。", "失败时最终输出固定拒答，并保存 pre-constraint answer。", "run_experiment.py", "test-E-r[1-3]", "有效 ID 不等于语义完全支持，仍需 judge/人工复核。"),
    ("拒答原因有哪些？", "包括 out-of-scope、no evidence、metadata 缺失、仓库/编号冲突、低相关和 citation validation failed。", "每条 E 结果保存 refusal_reason 与 retrieval_trace。", "DubboEvidenceGate", "test-E-r1/results.jsonl", "拒答 taxonomy 不是事实正确性的充分条件。"),
    ("如何处理跨仓库相同编号？", "显式 repository 过滤；未指定 repository 且同编号命中多个仓库时拒答为歧义。", "编号必须与 source_type 一起匹配。", "evidence_gate", "test_run_experiment.py", "用户未提供仓库时无法自动猜测。"),
    ("语料为什么不是全量 GitHub？", "两天与 API 预算约束下，每仓库取最近 40 Issue + 40 PR，Release 全量。", "截断条件、规模估计、偏差和 quota 都写入 manifest。", "datasets/manifests", "4136c20", "不能声称覆盖全部历史。"),
    ("如何清洗评论？", "去机器人状态、+1/same issue、短非技术评论，保留根因/修复/版本判断。", "每类过滤计数由脚本产生且 raw 评论仍保留。", "scripts/dubbo/clean", "datasets/statistics", "启发式可能漏掉简短但有价值的维护者评论。"),
    ("为何 raw 层保留 JWT？", "raw 层保持来源真实性，processed 层对示例 token 做占位符脱敏。", "检测到 4 处重复示例 JWT 后重建 processed/chunk hash。", "clean pipeline", "4136c20", "公开示例也不应进入生成上下文。"),
    ("数据可复现如何证明？", "manifest 固定 source commit、窗口、hash、数量和生成时间。", "下游重跑后核心文件 SHA-256 一致。", "datasets/manifests", "pipeline invariant logs", "GitHub 上游未来变化不影响冻结快照。"),
    ("评测集为什么不能叫人工？", "候选由 AI/确定性模板生成并由独立程序回开证据交叉验证，用户尚未审核。", "manifest 明确 user_confirmed=false。", "0004-evaluation-protocol.md", "6d5013e", "交叉验证证明来源，不证明人类认可。"),
    ("v1 评测集为什么废弃？", "把许可证 2.0、IP/依赖版本误当 Dubbo 行为差异。", "失败版本完整归档而不是删除困难题。", "datasets/evaluation/archive/v1", "0004-evaluation-protocol.md", "机械字段有效不等于语义有效。"),
    ("v2 为什么废弃？", "核验器删除 fenced code，误拒绝 YAML/properties 配置证据。", "v3 保留代码内容、仅移除围栏。", "datasets/evaluation/v2", "verify_and_freeze.py", "Markdown 规范化必须面向领域证据。"),
    ("冻结后如何防止数据泄漏？", "tune/test 独立，test hash 固定，golden 不根据系统输出改。", "A–E 只读 frozen/test.jsonl。", "datasets/evaluation/v3/frozen", "run manifests", "用户审核只能标注，不应改本轮 golden。"),
    ("A 方案是什么？", "仅向量，不改写、不重排。", "使用同一 embedding、answer、Prompt、Top-K。", "A-vector.json", "test-A-r[1-3]", "不是上游默认全功能配置。"),
    ("B 方案是什么？", "纯 BM25 关键词。", "同一 corpus/test/answer Prompt，embedding 配置保留但不调用。", "B-keyword.json", "test-B-r[1-3]", "本地 BM25 tokenizer 是实验实现。"),
    ("C 方案增加什么？", "向量+BM25+Dubbo field-first 适配+RRF。", "字段过滤在通道截断前，随后融合。", "C-hybrid.json", "test-C-r[1-3]", "不含 rerank/gate。"),
    ("D 方案增加什么？", "在 C 上增加固定 Qwen3 rerank。", "最多 20 候选送重排，保留 Top-10。", "D-hybrid-rerank.json", "test-D-r[1-3]", "重排提高效果与耗时都需看实测。"),
    ("E 方案增加什么？", "在 D 上增加 citation allow-list、evidence gate 和固定拒答。", "检索结果仍完整保存，生成上下文只用 gate 接纳证据。", "E-evidence-gate.json", "test-E-r[1-3]", "保守 gate 可能误拒答。"),
    ("如何保证控制变量？", "脚本比较模型、Prompt、Top-K、候选数、timeout、concurrency 等字段。", "五配置开关以外的控制字段必须相同。", "validate_experiment_configs.py", "run-validation.json", "不同方案算法开关本身是自变量。"),
    ("为什么每组跑三次？", "效果输出确定，性能仍有运行方差。", "报告 mean/min/max/population stddev。", "compute_metrics.py", "15 manifests", "三次不足以做严谨容量结论。"),
    ("Recall@K 分母是什么？", "61 条有答案 test；11 条拒答题不进入 Recall/MRR。", "golden raw/chunk 任一命中即记相关。", "compute_metrics.py", "metrics.json", "golden 集是 bounded evidence，不是所有可能相关文档。"),
    ("Top3 无关比例怎么定义？", "严格按 3×61 槽位，非 golden 或缺失都算无关。", "避免少返回候选反而虚假降低无关率。", "compute_metrics.py", "metrics definitions", "严格指标可能把合理非-golden 证据算无关。"),
    ("引用准确率怎么计算？", "规则版要求 cited chunk 属于 golden；另有 judge citation support。", "同时报告 allow-list validity、strict golden accuracy、completeness。", "compute_metrics.py", "metrics.json", "自动 judge 待人工复核。"),
    ("judge 为什么最终没有与回答模型分离？", "独立 qwen3:4b judge 输出重复、自相矛盾或截断，因此回退同一 instruct 模型。", "失败 v1 与 retry1 原样保留；最终分数必须标 same-model automatic judge。", "judge_answers.py", "qwen3-4b-test-v1 vs fallback-v2", "同模型自评存在明显偏差，必须人工复核。"),
    ("自动 judge 有什么局限？", "不是人工事实裁决，可能受 golden/rubric 和模型偏差影响。", "全部 hard/refusal 加稳定抽样进入待审核 checklist。", "judge-review-checklist.csv", "metrics.json", "未审核前必须标自动评分。"),
    ("TTFT 如何记录？", "流式 Ollama 首个非空 content 包的本地时钟差。", "同时保存 raw final event 的 prompt/eval duration 和 token。", "stream_answer", "test runs", "不包含网络公网时延。"),
    ("成本为何是 0？", "所有模型本地运行，没有计费 API 调用。", "每行 billed_cost_usd=0，电费明确未估。", "run_experiment.py", "metrics.json", "不能说计算没有资源成本。"),
    ("模型进程为何隔离？", "单 Ollama 进程交替 embedding/answer 会驱逐模型。", "11434 固定 embedding、11436 固定 answer/judge，开发观测 load 明显下降。", "start_answer_server.sh", "dev-A-answer runs", "开发观测不作为正式性能结论。"),
    ("smoke 发现了什么关键 bug？", "field-after-truncation 让 4 条精确 Issue 变成空结果。", "旧 r1 保留，修复后 r2 重跑。", "experiments/README.md", "fdfe8ee", "这证明 smoke 要看结果而非只看 exit 0。"),
    ("失败案例是否只挑修好的？", "否，至少 10 类且多数未修复。", "包含数据缺失、漏召回、误召回、重排、幻觉、错拒答等。", "failure-cases.md", "failure-cases.json", "自动分类仍需用户复核。"),
    ("最小运行时依赖是什么？", "JDK17、PostgreSQL/pgvector、Redis、MinIO、Ollama。", "本地 profile 避免非必要 MCP/RocketMQ 路径。", "infra/docker-compose.local.yml", "fb696ce", "UI 异步文档路径仍需要 RocketMQ。"),
    ("为什么 JDK25 构建失败？", "上游目标 Java17，JDK25 下 Lombok 注解处理未按预期生效。", "切到 OpenJDK17 后 clean package 成功。", "runtime-audit.md", "build logs", "没有宣称修复所有 JDK25 兼容性。"),
    ("真实 RAG 首次失败是什么？", "会话标题超 varchar(128)，不是向量检索失败。", "增加确定性截断并补 4 个单测后真实 SSE 成功。", "ConversationTitleGenerator", "fb696ce", "这是运行时复现修复，不是 Dubbo 检索核心贡献。"),
    ("RocketMQ 为什么未进入最小实验？", "同步实验 runner直接读取 frozen corpus，不走 UI 异步分块。", "审计仍确认 RocketMQ 是上传分块主链路依赖。", "repository-audit.md", "runtime decision", "不能说项目完全不需要 RocketMQ。"),
    ("ES 是否启用？", "上游支持 ES keyword channel，但本地 A–E 使用可复现内存 BM25。", "这是为了冻结版本和减少外部漂移。", "repository-audit.md", "B/C/D/E configs", "不能把实验 BM25 等同于生产 ES 性能。"),
    ("向量索引如何证明完整？", "shape 4,668×1,024，顺序与 chunks.jsonl 一致并有 SHA。", "manifest 记录 corpus hash、usage tokens 和构建耗时。", "build_experiment_index.py", "experiments/index/manifest.json", "NPZ 是实验索引，不是线上向量库容量验证。"),
    ("结构化 citation 包含什么？", "chunk/raw/source/repository/number/version/title/url/collected_at。", "每个检索 hit 和 SSE evidence 事件保留。", "ChunkCitation", "4b28227", "部分源本身没有 version/number 时允许 null。"),
    ("如何处理低相关域外问题？", "domain_scope 和 lexical coverage 等规则拒答。", "面包问题真实 SSE 返回 OUT_OF_SCOPE。", "DubboEvidenceGate", "evidence-gate-smoke", "规则不能覆盖所有隐式域外问题。"),
    ("如何现场演示？", "演示配置键、Issue #1178、跨仓库问题和域外拒答。", "同时展示 SSE evidence 与对应公开 URL/原始 JSONL。", "reports/interview.md", "runtime evidence", "演示是功能证明，不是统计结果。"),
    ("哪些内容绝不能写简历？", "企业级、生产高并发、高可用、线上用户或虚构提升。", "evidence map 对无代码/实验声明标 prohibited。", "reports/evidence-map.md", "user constraints", "只写本地可复现实验与代码事实。"),
    ("为什么保留失败 run？", "防止只展示成功结果和调参后覆盖。", "run 目录不可覆盖，dev/smoke 失败均入 Git。", "run_experiment.py", "experiments/runs/dev-*", "开发 run 不进入正式汇总。"),
    ("如何验证汇总可重算？", "compute_metrics 只读 raw results 与 raw judge JSONL。", "CSV/JSON 都由同一脚本生成，run hash 先校验。", "compute_metrics.py", "metrics.json", "改脚本会产生新 commit，旧汇总仍可按旧 commit 重算。"),
    ("项目当前最大的未完成项？", "用户尚未审核评测与 judge checklist。", "代码、数据和实验完成不等于人工认可。", "review-checklist.csv", "evidence-map.md", "审核前简历数字必须标注自动候选评测。"),
]


def interview() -> str:
    lines = ["# Interview guide", "", "## Three-minute introduction", "", "I froze and audited an upstream RAG system, then adapted it to Apache Dubbo evidence retrieval. I built a source-preserving corpus pipeline, added Dubbo field parsing and field-first retrieval, implemented structured citations and a deterministic evidence gate, froze a cross-verified candidate evaluation set, and ran five controlled schemes three times each. Every number maps to raw JSONL and a Git commit. The important boundary is that the hybrid framework is inherited, the evaluation is not yet human-reviewed, and the observed performance is local single-concurrency evidence.", "", "## Technical follow-ups", ""]
    for index, (question, short, deep, code, evidence, boundary) in enumerate(INTERVIEW_ITEMS, start=1):
        lines.extend([
            f"### {index}. {question}", "",
            f"- 简答：{short}",
            f"- 深入：{deep}",
            f"- 代码位置：`{code}`",
            f"- 实验依据：`{evidence}`",
            f"- 边界：{boundary}", "",
        ])
    lines.extend(["## Truthfulness pressure test", "", "- 能否在 30 秒内打开任一指标对应的 raw JSONL？", "- 能否指出上游 RRF 与本分支 field adapter 的不同 commit？", "- 能否解释为什么 user_confirmed=false？", "- 能否展示失败 run 而不是只展示最终结果？", "- 能否说明本地延迟为何不是生产容量数据？", "", "## Live demo questions", "", "1. `dubbo.protocol.port` 如何配置？", "2. apache/dubbo-admin Issue #1178 的状态是什么？", "3. dubbo-go 与 dubbo-go-pixiu 的关系证据来自哪里？", "4. 一个不存在的 Issue 应如何拒答？", "5. 面包配方为何返回 OUT_OF_SCOPE？", "", "## Still unproven", "", "- 生产流量、高并发、可用性和线上用户价值。", "- 人工评测一致性。", "- 超出冻结时间窗口的完整 GitHub 历史覆盖。", "- 云模型或不同硬件上的效果/成本。", "", "## Minimum owner tasks", "", "1. 审核 `datasets/evaluation/v3/review-checklist.csv`。", "2. 审核 `experiments/summaries/judge-review-checklist.csv`。", "3. 现场复跑至少一个 E 查询并确认公开引用。", "4. 只从 `reports/evidence-map.md` 中 allowed/conditional 条目选择简历表述。", ""])
    return "\n".join(lines)


def main() -> int:
    summary = json.loads(SUMMARY.read_text(encoding="utf-8"))
    evidence_commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / "experiment-report.md").write_text(experiment_report(summary), encoding="utf-8")
    (REPORTS / "evidence-map.md").write_text(evidence_map(evidence_commit), encoding="utf-8")
    (REPORTS / "resume.md").write_text(resume(summary), encoding="utf-8")
    (REPORTS / "interview.md").write_text(interview(), encoding="utf-8")
    print(json.dumps({"status": "success", "reports": ["experiment-report.md", "evidence-map.md", "resume.md", "interview.md"], "interview_questions": len(INTERVIEW_ITEMS), "evidence_commit": evidence_commit}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
