# 上游来源与差异查看

## 上游信息

| 项目 | 值 |
|---|---|
| 上游项目 | `nageoffer/ragent` |
| 上游仓库 | <https://github.com/nageoffer/ragent> |
| 上游 remote | `upstream` |
| 上游基准 commit | `2c9c4734f3d452f754eb8121cff688baa578cbef` |
| 当前仓库首次 Dubbo 改造 commit | `6234d69`（仓库与运行时审计） |
| 首个 Dubbo 功能改造 commit | `4136c20`（Dubbo 语料采集与处理） |
| 本轮品牌改造前 commit | `795233412db5f059d330c4ee41f4354b01c72e63` |
| 保留许可证 | Apache License 2.0 |

## 历史与仓库关系

`mochengqian/Dubbo-RAG` 在 GitHub 仓库元数据中不是 GitHub 的 fork 类型，但本地历史与 `nageoffer/ragent` 保持共同祖先。首次品牌改造审计时，`main`、`HEAD` 与 `upstream/main` 的 merge-base 均为上游基准 commit `2c9c4734f3d452f754eb8121cff688baa578cbef`。

本项目没有重新初始化 Git、改写提交作者、压缩上游历史或强制覆盖分支。GitHub Contributors 应继续按照实际提交历史展示。

## 上游许可证与 NOTICE

根目录 `LICENSE` 保留上游 Apache License 2.0 全文。审计当前 checkout 与 `upstream/main` 根目录时均未发现独立 `NOTICE` 文件，因此本项目没有可继承或可删除的上游 NOTICE 内容，也没有虚构新增 NOTICE。

源码中原有的 Apache License / ASF 风格文件头保持不变。第三方依赖的作者、包名和许可证声明不在品牌替换范围内。

## 主要上游模块

- `bootstrap`：Spring Boot 应用、通用入库、检索、会话、MQ、管理 API；
- `framework`：通用约定、Web、缓存、幂等和基础组件；
- `infra-ai`：模型 Provider、模型选择、路由和健康状态；
- `mcp-server`：上游 MCP 示例服务；
- `frontend`：React/Vite 聊天页和管理后台基础界面。

这些模块的存在不表示它们由 mochengqian 从零实现。

## 本项目主要修改范围

- Dubbo 官方文档及公开仓库 Issue、PR、Release 的采集、清洗、分块和 manifest；
- Dubbo 元数据模型与 repository/version/config/error/Issue/PR/Release 查询解析；
- 检索候选的字段过滤、精确命中加权和引用元数据透传；
- 回答前证据门禁、结构化引用、拒答原因和 SSE/eval 输出；
- Dubbo 固定评测集、A–E 对比实验、失败案例和可复现证据；
- Dubbo-RAG 项目文档、用户可见品牌和本地运行配置。

完整逐项边界见 [`docs/CONTRIBUTION_BOUNDARY.md`](docs/CONTRIBUTION_BOUNDARY.md)。

## 查看个人改造

先获取上游，再比较基准到当前分支：

```bash
git remote add upstream https://github.com/nageoffer/ragent.git
git fetch upstream
git diff 2c9c4734f3d452f754eb8121cff688baa578cbef..HEAD
```

也可以按提交查看：

```bash
git log --oneline 2c9c4734f3d452f754eb8121cff688baa578cbef..HEAD
```

Modifications Copyright 2026 mochengqian
