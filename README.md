# Dubbo-RAG

面向 Apache Dubbo 开发者的技术知识检索与故障排查实验项目。

项目已经构建一份有边界、可复现的公开资料快照，数据来自 Apache Dubbo 官方文档，以及 `dubbo-go`、`dubbo-go-pixiu`、`dubbo-admin` 公开仓库中的 Issue、PR 和 Release。当前实现用于配置查询、错误线索定位、版本与变更追踪、跨仓库检索，并在回答前检查来源元数据与证据支持度。

本项目由 [mochengqian](https://github.com/mochengqian) 维护，并独立完成本仓库中的 Dubbo 领域数据处理、查询解析、检索适配、证据门禁和评测改造。底层通用 RAG 框架基于开源项目 [`nageoffer/ragent`](https://github.com/nageoffer/ragent) 修改，原始框架能力不计入个人实现成果。

> 非 Apache 官方项目。当前项目用于技术研究与可复现实验，不声明已用于生产环境。

## 项目简介

Dubbo-RAG 关注“检索到什么、证据来自哪里、什么时候不应该回答”，而不是把通用大模型能力包装成领域知识。当前代码在上游通用 RAG 主链路中加入了 Dubbo 元数据、字段解析、候选过滤与加权、结构化引用和确定性证据门禁。

主要场景：

- 查询 Dubbo 配置项及其相关文档；
- 按错误签名、异常类或配置线索定位可能相关的公开资料；
- 追踪 Issue、PR、Release 和版本状态；
- 在 `dubbo-go`、`dubbo-go-pixiu`、`dubbo-admin` 之间检索关联信息；
- 返回可核验的 chunk、仓库、来源类型和公开 URL；
- 在没有引用元数据、字段冲突或证据相关度不足时拒绝回答。

## 解决的问题

通用向量检索很容易忽略仓库、Issue 编号、状态、版本和配置键等强约束。Dubbo-RAG 将这些约束保存在数据元数据中，并在生成回答之前参与检索与证据判断，减少“语义相似但事实对象不一致”的候选进入回答上下文。

项目不会保证每个问题都有答案。对于快照未覆盖、公开资料没有明确说明或证据门禁拒绝的情况，预期行为就是返回证据不足。

## 当前实现范围

| 能力 | 当前状态 | 代码或数据证据 |
|---|---|---|
| Dubbo 文档、Issue、PR、Release 采集与清洗 | 已实现 | `scripts/dubbo/collect/`、`scripts/dubbo/clean/`、`datasets/manifests/` |
| Dubbo 元数据与查询字段解析 | 已实现 | `rag/dubbo/query/`、`KnowledgeChunkCreateRequest` |
| 仓库、来源、状态、Issue/PR/Release 等字段适配 | 已接入检索链路 | `rag/dubbo/retrieval/`、`MultiChannelRetrievalEngine` |
| 结构化来源引用 | 后端已实现 | `ChunkCitation`、SSE `evidence` 事件、`/rag/eval` |
| 证据不足拒答 | 已接入回答前门禁 | `rag/dubbo/evidence/`、`StreamChatPipeline` |
| 固定评测集与 A–E 检索对比 | 已实现；人工复核未完成 | `datasets/evaluation/v3/`、`experiments/` |
| 前端独立的引用详情面板 | 规划中 | 当前前端尚未消费结构化 `evidence` 事件 |
| 持续增量同步 GitHub 状态 | 规划中 | 当前使用冻结快照，需手动重跑采集 |

更细的来源与个人贡献边界见 [`docs/CONTRIBUTION_BOUNDARY.md`](docs/CONTRIBUTION_BOUNDARY.md)。

## 系统架构

```mermaid
flowchart LR
    A["Apache Dubbo 公开文档与仓库"] --> B["采集、清洗、去重与分块"]
    B --> C["带仓库、版本、Issue/PR 等字段的语料"]
    C --> D["PostgreSQL / pgvector"]
    Q["用户问题"] --> P["Dubbo 查询解析"]
    P --> R["向量检索与字段适配"]
    D --> R
    R --> G["证据门禁"]
    G -->|"证据充分"| L["带引用的回答"]
    G -->|"证据不足或冲突"| X["拒绝回答"]
```

上图只突出本项目的 Dubbo 领域改造。文档入库、通用检索通道、模型调用、会话管理和基础管理界面来自上游 ragent 框架。

## 数据来源

当前冻结快照包含以下公开来源：

| 来源 | 内容 | 边界 |
|---|---|---|
| `apache/dubbo-website` | 官方文档 | 固定 commit 下的公开文档快照 |
| `apache/dubbo-go` | Issue、PR、Release | 按采集窗口截取，不是完整历史 |
| `apache/dubbo-go-pixiu` | Issue、PR、Release | 按采集窗口截取，不是完整历史 |
| `apache/dubbo-admin` | Issue、PR、Release | 按采集窗口截取，不是完整历史 |

精确 commit、采集上限、时间、过滤原因和哈希记录在 `datasets/manifests/`、`datasets/statistics/` 与 `evidence/hashes/`。原始数据保留公开来源内容；处理层会做确定性清洗和示例敏感串替换。

## Dubbo 领域化改造

当前主链路中的领域改造包括：

1. 从问题中解析 repository、source type、state、Issue/PR 编号、Release、版本、配置键、类名、异常名和错误签名。
2. 在候选截断前应用字段冲突过滤与精确字段加权，避免目标 Issue 在通用 Top-K 中提前丢失。
3. 在 PostgreSQL、Milvus 和 Elasticsearch 检索结果中透传来源元数据并投影为稳定引用。
4. 在调用回答模型前验证来源完整性、显式字段一致性与词面支持度。
5. 只把门禁接纳的 chunk 放入生成上下文；拒绝路径跳过回答模型调用。
6. 通过 SSE `evidence` 事件和评测接口暴露引用、URL、拒绝原因与检索 trace。

这些改动可以通过以下命令与上游基准比较：

```bash
git diff 2c9c4734f3d452f754eb8121cff688baa578cbef..HEAD
```

## 快速启动

本地路径已在 macOS、OpenJDK 17、Docker、PostgreSQL/pgvector、Redis、MinIO 和 Ollama 上完成过 smoke 验证。不同平台需要自行调整 `JAVA_HOME` 和模型服务路径。

### 1. 准备本地配置

```bash
cp infra/env.example infra/.env.local
```

编辑 `infra/.env.local`，替换本地数据库、Redis 和对象存储口令。不要提交该文件。

### 2. 启动基础依赖

```bash
bash scripts/dubbo/runtime/up.sh
```

该 Compose 只启动 PostgreSQL/pgvector、Redis 和 MinIO，不包含后端、前端、RocketMQ 或 Elasticsearch。

### 3. 准备本地模型

```bash
ollama pull qwen3:4b-instruct
ollama pull qwen3-embedding:0.6b
```

### 4. 构建并启动后端

```bash
JAVA_HOME=/path/to/jdk-17 bash scripts/dubbo/runtime/build.sh
JAVA_HOME=/path/to/jdk-17 bash scripts/dubbo/runtime/start-backend.sh
```

后端默认监听 `http://127.0.0.1:9090/api/ragent`。`/api/ragent` 是继承自上游的兼容 API 路径，暂未重命名。

### 5. 启动前端

```bash
cd frontend
npm ci
npm run dev
```

初始化账号仅用于本地实验：`admin / admin`。首次启动后应立即修改口令，且不要把这套默认凭据用于对外服务。

## 配置说明

常用本地开关位于 `bootstrap/src/main/resources/application-local.yaml` 和 `infra/env.example`：

| 配置 | 作用 | 本地默认 |
|---|---|---|
| `RAG_DUBBO_FIELDED_RETRIEVAL_ENABLED` | 启用 Dubbo 字段过滤与加权 | `true` |
| `RAG_DUBBO_EVIDENCE_GATE_ENABLED` | 启用证据门禁 | `true` |
| `RAG_DUBBO_EVIDENCE_MAX_CITATIONS` | 进入生成上下文的最大引用数 | `20` |
| `RAG_DUBBO_EVIDENCE_MIN_LEXICAL_COVERAGE` | 最低词面支持阈值 | `0.08` |
| `RAG_OLLAMA_ENDPOINT` | 本地 Ollama 服务地址 | `http://127.0.0.1:11434` |

远程模型 Provider 配置属于上游通用模型路由能力。本地复现实验不要求填入远程 API Key。

## 评测方法

评测资料位于 `datasets/evaluation/v3/`。固定集合由脚本从冻结语料生成并做独立规则核验，当前仍标记为 `user_confirmed=false`，因此不应称为人工评测集。

```bash
python3 scripts/dubbo/evaluate/validate_frozen.py
python3 scripts/dubbo/evaluate/validate_experiment_configs.py
python3 scripts/dubbo/evaluate/run_experiment.py \
  --config experiments/configs/A-vector.json \
  --run-id local-smoke-a \
  --limit 10
```

A–E 配置用于对比向量检索、字段适配、重排与证据门禁等组合。实验保存原始结果、配置、语料和模型标识；仓库中的本地结果不是生产容量、在线效果或普遍准确率声明。

## 项目结构

```text
bootstrap/              Spring Boot 主应用与 Dubbo 领域调用链
framework/              上游通用约定与基础设施封装
infra-ai/               上游模型 Provider 与路由实现
frontend/               React / Vite 用户与管理界面
scripts/dubbo/          Dubbo 数据、导入、评测和证据脚本
datasets/               冻结原始数据、处理数据、评测集与 manifest
experiments/            A–E 配置、runner 与原始实验结果
docs/                   审计、决策记录和贡献边界
evidence/               命令、环境、哈希和验证证据
infra/                  本地可复现依赖配置
```

## 已知限制

- 数据是有边界的冻结快照，不会自动反映最新 Issue、PR 或 Release 状态。
- 本地 HTTP 导入记录是限量 smoke；完整语料索引主要用于离线实验。
- 字段解析采用确定性规则，不能覆盖所有自然语言写法和历史命名。
- 证据门禁偏保守，可能拒绝实际上可回答但词面支持不足的问题。
- 后端已输出结构化来源，当前前端还没有独立的引用详情面板。
- 固定评测集和自动评分清单仍等待人工复核。
- 没有生产流量、高可用、容量或线上用户数据，项目不作相关声明。

## 维护者与贡献边界

当前项目维护者与代码所有者为 [mochengqian](https://github.com/mochengqian)。

Dubbo 领域数据、检索适配、评测和后续功能迭代由 mochengqian 在本仓库中完成。通用 RAG 框架、模型路由、通用文档 Pipeline、会话、限流、MQ 和基础管理界面来源于上游，不作为个人从零实现成果。

逐项证据见 [`docs/CONTRIBUTION_BOUNDARY.md`](docs/CONTRIBUTION_BOUNDARY.md)，上游基准与比较方式见 [`UPSTREAM.md`](UPSTREAM.md)。

## 上游来源

本项目的通用 RAG 框架基于开源项目 [`nageoffer/ragent`](https://github.com/nageoffer/ragent) 修改。上游基准 commit 为 `2c9c4734f3d452f754eb8121cff688baa578cbef`，原有 Git 历史、提交作者和 Apache-2.0 许可证均保留。

## 许可证

本项目沿用上游的 [Apache License 2.0](LICENSE)。仓库审计时，上游根目录未提供独立 `NOTICE` 文件；本项目没有删除或改写任何上游 `NOTICE`。

Apache Dubbo 是 Apache Software Foundation 的项目。本仓库仅使用公开资料开展非官方技术实验，不代表 Apache Software Foundation 或 Apache Dubbo 项目立场。

Modifications Copyright 2026 mochengqian
