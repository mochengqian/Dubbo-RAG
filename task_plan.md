# Apache Dubbo 领域 RAG 执行计划

## 目标

基于 `mochengqian/Dubbo-RAG` 的 `main` 精确基线，在 `feat/dubbo-rag` 分支完成可运行、可复现、可评测、证据可追溯的 Dubbo 领域 RAG 改造。严禁虚构数据与指标。

## Owner 判断

- 是否值得做：值得；工程价值来自领域数据治理、字段化检索和证据门禁，而非重复宣称上游 RAG 框架能力。
- 应该放在哪一层：数据采集/清洗独立脚本；查询解析与检索适配进入现有检索链路；引用和门禁进入回答编排层。
- 最小正确方案：先冻结上游与运行时事实，再用小规模真实数据打通端到端，最后冻结评测并执行 A-E 对比。
- 不应该做：不为凑齐目录写空壳；不在无原始结果时写指标；不更改冻结测试标准答案；不提交密钥。
- 主要风险：上游依赖不可用、API 密钥缺失、GitHub 限流、模型成本、两天窗口内数据规模过大。
- 验证方式：命令日志、源码调用链审计、测试、真实 API 响应、数据哈希、独立实验配置与可重算报告。

## 阶段

| 阶段 | 内容 | 状态 | 验收证据 |
|---|---|---|---|
| 1 | 环境检测、克隆、冻结 SHA、开发分支、源码事实审计 | 已完成 | `evidence/environment/`、`docs/audit/`、`evidence/code-capabilities.json`、commit `6234d69` |
| 2 | 最小可运行环境与端到端 smoke | 已完成 | `infra/`、启动日志、API 响应、commit `fb696ce` |
| 3 | Dubbo 结构化采集、清洗、去重、分块 | 已完成 | `datasets/`、manifest、统计、哈希、commit `4136c20` |
| 4 | 元数据、查询解析、字段化混合检索 | 已完成 | commits `74a89a2`、`c4fa21c`；19 tests、100 metadata vectors、exact issue smoke |
| 5 | 结构化引用、证据门禁、拒答 | 已完成 | commit `4b28227`；31 focused tests、真实 allow/refuse SSE |
| 6 | 候选生成、证据交叉核验、冻结评测集 | 已完成 | commit `6d5013e`；canonical v3：103 条 frozen、31/72 split、SHA-256、61 条 checklist |
| 7 | A-E 实验 runner、10 条 smoke、每组 3 次完整运行 | 已完成（待提交原始结果） | runner commit `8c075d6`；15 runs、1,080 rows、0 execution failure |
| 8 | 指标汇总和至少 10 个失败案例 | 已完成（待提交） | 确定性汇总可重复哈希；10 类真实失败；自动评分待人工复核 |
| 9 | 证据映射、简历和面试材料 | 已完成 | commits `c55fa15`、`22aca65`；`reports/` |
| 10 | 最终验收、人工确认清单 | 等待用户人工确认 | `evidence/final-validation.json`、`reports/status.md`、两份 checklist |
| 11 | Dubbo-RAG 品牌、文档、许可证与项目元数据改造 | 已完成 | README、UPSTREAM、贡献边界、前后端构建、残留扫描、5 个本地提交 |

## 当前执行顺序（阶段 9）

1. 提交 15 次完整运行、评分原始输出、可重算指标与失败案例机器数据。
2. 生成并核对实验报告、证据映射、简历和 50+ 技术追问。
3. 重跑 Java/Python/数据/实验验证，固化最终哈希与状态表。
4. 复制最终用户交付文档到 `outputs/`，仓库内仍保留 canonical 版本。

## 当前执行顺序（阶段 11）

1. 在现有 `feat/dubbo-rag` 分支冻结品牌改造前 Git、许可证、上游和用户可见文案基线。
2. 根据当前已进入调用链的 Dubbo 数据、字段检索、引用、门禁和评测代码重写贡献边界。
3. 仅修改用户可见品牌、部署元数据、默认文案和无关商业资产，保留包名、API、历史与合法归属。
4. 运行 Java 17 Maven 测试、前端构建、diff check 和残留审计，随后按关注点拆分本地提交且不推送。

## 错误记录

| 时间 | 错误 | 尝试 | 处理 |
|---|---|---:|---|
| 2026-07-14 | 初始目录不是 Git 仓库 | 1 | 按用户要求从上游克隆，不视为项目故障 |
| 2026-07-14 | `rg --glob *.java` 被 zsh 提前展开 | 1 | 将 glob 作为独立引用参数传给 `rg`，重跑成功 |
| 2026-07-14 | 测试清单包含不存在的模块 test 目录，`rg` 返回 2 | 1 | 已确认仅 `bootstrap/src/test` 存在；后续仅扫描存在目录 |
| 2026-07-15 | Maven Central 下载 `groovy-3.0.9.jar` 提前结束（期望 8,004,986，收到 7,739,712 字节） | 1 | 保留失败日志并重试，第二次已成功下载、进入编译 |
| 2026-07-15 | JDK 25 编译时 Lombok getter/setter/`log` 均未生成 | 1 | 根 POM 声明 Java 17；安装 JDK 17 后重跑，不以手工补方法绕过 |
| 2026-07-15 | Redis 容器运行但健康检查失败，Compose `--wait` 持续等待 | 1 | 健康命令用单引号包住变量，导致容器 shell 不展开口令；改为双引号后重建验证 |
| 2026-07-15 | PostgreSQL 容器在 Docker `start` API 阻塞，MinIO/Redis 无同类问题 | 2 | 唯一差异是工作目录 SQL bind mount；改为固定基础镜像 + 构建时 COPY 两份上游 SQL |
| 2026-07-15 | 后端已连通 Redis/MinIO/PostgreSQL，但因 RocketMQ nameserver 缺失在 listener 生命周期启动失败 | 1 | 为三类消费者和通用事务监听器增加默认开启的 `rag.async.enabled` 条件；local profile 关闭，保持上游默认行为 |
| 2026-07-15 | 增量 package 的 `target/classes` 出现陈旧 `RagentApplication 2.class`，repackage 判断有两个主类 | 1 | 源码仅有一个主类；运行时构建脚本改为 `mvn clean package` 清除陈旧产物 |
| 2026-07-15 | 后端运行时执行 `mvn clean` 删除其启动 JAR，关闭钩子随后无法懒加载 Logback 类 | 1 | 后续固定顺序为先停后端、再 clean build、再启动；不在运行实例上覆盖构建产物 |
| 2026-07-15 | 首次 RAG SSE 180 秒超时；trace 显示标题生成耗时 219,083 ms，随后 `t_conversation.title varchar(128)` 插入失败 | 1 | 原因是提示词长度约束没有代码约束，且思考型本地模型违反简短标题要求；已加入按 Unicode 码点截断及数据库 128 字符上限，4 个单测通过 |
| 2026-07-15 | `apache/dubbo-website` 稀疏 Git clone 在远程协商阶段超时（curl 28） | 1 | 保留失败日志，切换 GitHub Tree API 冻结文件列表 |
| 2026-07-15 | `raw.githubusercontent.com` 独立探针 20 秒超时，并发文本下载同样无输出 | 1 | 改用认证 GitHub Blob REST API；token 只在采集进程内存中使用，不输出不落盘，744 条文档成功采集 |
| 2026-07-15 | 未显式指定 JDK 17 的 Maven 测试再次出现全项目 Lombok 方法缺失 | 1 | 失败日志保留；显式设置 `JAVA_HOME=/opt/homebrew/opt/openjdk@17` 后 10 个聚焦测试通过 |
| 2026-07-15 | 阶段三 HTTP 导入仅传正文和序号，向量 metadata 只有 doc_id/chunk_index | 1 | 扩展 Chunk API/业务表元数据持久化，重新导入新 collection；100/100 raw_id/repository/url 已由 SQL 验证 |
| 2026-07-15 | 首次真实字段检索 smoke 中 exact issue 被 Fusion 候选截断提前移除 | 1 | 保留失败响应；字段适配前移到 Fusion 前且 RRF 继承 boost，同一查询复测精确 Issue chunk 排名第 1 |
| 2026-07-15 | evidence gate 首个词面相关单测把通用 `Dubbo` 标题误当作语义支持 | 1 | 将领域名作为 scope hint 而非相关性 token，复测 27/27 通过 |
| 2026-07-15 | 首次真实 SSE 没有 evidence 事件 | 2 | 定位为上游 trace 装饰器未转发新回调；补转发、纳入装饰链单测，最终 SSE smoke 通过 |
| 2026-07-15 | 对 clean 后不存在的 Surefire XML 求哈希失败 | 1 | 不伪造测试产物；以命令原始 stdout/stderr 保留测试结果，阶段 hash 仅覆盖实际存在的响应文件 |
| 2026-07-15 | 首次候选生成出现重复问题 | 1 | 版本文档产生相同仓库/版本对问句；在构建入口做确定性去重并让 Issue/PR 编号进入故障问句 |
| 2026-07-15 | v1 机械核验通过但语义抽样发现依赖 PR/许可证版本伪装成故障和兼容性题 | 1 | v1 原样归档，不用于实验；故障题限制到真实 Issue，版本题改用十个明确来源边界 |
| 2026-07-15 | v2 核验器删除整个 Markdown fenced code，错误拒绝 19 个配置键 | 1 | v2 原样保留；v3 只移除围栏标记并保留 YAML/properties 内容，103 条通过 |
