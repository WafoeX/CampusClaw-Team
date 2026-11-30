# 第 8 课异步任务收尾安全自查规约

## 变更说明

按[第 8 课任务清单](https://devops.hello1023.com/课程任务清单-第8课.html)起草[独立 OpenSpec 变更](../../openspec/changes/archive/2026-11-04-add-post-async-security-precheck/proposal.md)。细化课程 SEC-01–07、资产检查入口、脱敏归档和复验条件，复用异步变更的并发及事务证据。

- `openspec-propose` 的输入为课程清单和异步任务收尾自查。读取 AGENTS、README、OpenSpec 配置、异步变更提案与任务、相关授权和技能契约，以及 Makefile 和已有扫描脚本。按 CLI 依赖顺序生成 proposal、spec、design、tasks。
- `project-review` 的输入为新变更及四份规划产物。对照安全、评审和相关工程规范，检查课程覆盖、判定口径、上游证据分工及后续任务状态。

- 本次修订用 `openspec-update-change` 读取四份既有规划产物，以用户贴出的正式清单为验收输入，将 SEC-01–07 改为可独立定位的条款，并同步提案、设计和任务。用 `project-review` 复核三段式、固定报告路径、原始红项保留和仓库门禁边界。

## 验证记录

| 检查 | 结果 |
| --- | --- |
| 课程原页 | 网页读取工具及默认网络尝试未取得页面，后续用 `curl -fsSL` 取得原页并读取正式清单。 |
| `openspec status --change 2026-11-04-add-post-async-security-precheck` | 退出 0，规划产物 4/4。 |
| `openspec validate 2026-11-04-add-post-async-security-precheck --strict` | 退出 0。 |
| 文档核对 | 四份规划文档本地链接可解析，14 条场景均有前置条件、操作和可观测结果，覆盖课程 SEC-01–07，实施任务均未勾选。 |
| 本次修订复核 | 再次运行目标变更严格校验，退出 0。七条独立 SEC 条款、16 个三段式场景、六个固定报告路径、本地链接及未勾选状态检查通过。 |
| 运行取证 | 应用门禁、候选冷启动、资产扫描、七项自查和跨成员复验均未执行，等待异步任务收尾后的可运行候选。 |

## 评审结论

规划自检通过，待小组人工评审。正式测验提交维持现有 201 契约，拟以 AI 候选题演示 202。该映射及无独立评分写入路由时的课程 SEC-04 复验方式待任课教师确认；确认前相应课程条件保留为缺项。待实施阶段记录真实红绿、复验结果与报告路径。

## 2026-11-13 技术预检

候选 `4aa4953bd08cf0bb397ecce6416300a41c7c2ad5`。GitHub API 核对主干保护启用，应用和 MCP 镜像修订标签与候选一致。以两班合成身份、MySQL、Qdrant 和 Kafka 运行验证。隔离环境中的模型替身提供固定答案和 token 用量，应用、协议适配器和真实存储照常运行。

使用 `openspec-apply-change` 读取四项规划并严格校验，使用 `project-add-tests` 编写同源权限、事务及扫描失败回归，使用 `project-review` 对照安全、测试、运维、评审规范核验记录。候选和命令见 [README](../../README.md#课末安全预检)。仅允许六份固定脱敏 Markdown 入库，扫描缓存、原始运行日志、镜像和私有环境均由忽略规则覆盖。

| 范围 | 实际证据与结论 |
| --- | --- |
| 接口入口、业务与数据库 | 候选冷启动和权限用例通过。五个匿名请求均 401；A/B 两班有正向检索、外班为 0 条；三类配置越权均 403，数据库快照不变；内部评分的直接 HTTP 对照 405，四表一致。记录于 [SEC-01–07](../../reports/security-precheck.md) 和 [SEC-02](../../reports/risk-authz.md)。首次夹具在 Flask 已开始处理请求后注册测试端点，修正装配顺序后重测。模板正向 PATCH 带了仅创建允许的字段，修正后取得有效结果。 |
| 公共函数和错误处理 | 复用现有 Compose、Gitleaks 和 Trivy，新增分项汇总。扫描替身验证首项失败后继续、阻断阈值、缺资产、工具错误和脱敏。真实 Gitleaks 合成检测 1，清理后 0。 |
| 安全 | 实测 SEC-07 红项。隔离运行行能关联操作者、技能、状态和耗时，模型日志用量没有请求标识。保留复现入口和拟修复层级。候选历史、工作区、页面、日志、双镜像扫描零命中。漏洞库不可用，SEC-06 不作通过判定。 |
| 性能及事务 | Kafka/MySQL 复测通过。八名学生交卷 8/8，P95 233.43 ms；候选 22 次 202，受理 P95 27.21 ms；故障重放两次只生效一批。追加正常路径 202、三态、一次发件、一次结果及零孤儿断言。数据见[并发](../../reports/risk-concurrency.md)与[事务](../../reports/risk-transaction.md)。这些是隔离样本，容量压测属于后续验收。 |
| 门禁 | 全仓严格 OpenSpec 12 项通过，目标变更严格校验、Ruff、分层和场景映射通过。464 项单元/API 和 4 项启动通过，既有 7 项隔离 Compose、预检及补充 Kafka 用例均实际通过。完整 `make check` 在 Trivy 漏洞库更新超时后退出 2，后续集成门禁步骤在该命令中未执行。`make check-security` 依赖分项失败，其余六个范围继续并通过。 |

### 专项矩阵与未完成项

- 已复用并实跑基础回归：资料、检索、配置、流式、工具、任务的跨班与本人边界，真实 MCP 受控调用、参数过滤、撤销与答案门控，MySQL/Kafka 恢复。既有单元检查覆盖出站候选限制及不合法响应。
- 1.3 保留未完成。专项组合矩阵以及独立的授权/发布规则破坏演练尚未执行，已有基础回归不能填作这些证据。
- 2.2 保留未完成。候选凭据扫描已完成，锁定依赖的 High/Critical 尚无有效基线。原始失败和分项结果见 [资产基线](../../reports/security-baseline.md)。
- 3.1 已复核现有候选题 202 和交卷 201。课程异步作业 202 与独立评分写入的等价仍待课程确认，保持缺项。
- 3.2 已有两个复跑入口和六份固定路径。独立真人复验尚未执行，按项目最终验收 4.1 回填 [review-01](../../reports/review-01.md)。3.4 完整技术交接等待资产审计及专项矩阵。合并前人工代码评审待执行。

### 3.1 异步证据复核

PR #29 合入后在 `d50e91b` 复跑真实 MySQL、Kafka 和课程网关，隔离集成 2 项通过。普通候选任务记录 202、任务标识及三个状态，同一事件成功投递 1 次、结果 1 份、孤儿 0。正式交卷与故障重投另有快照和计数。3.1 技术项完成，作业 202 和 SEC-04 的课程等价仍为最终验收 1.5 缺项。见[事务复核](../../reports/risk-transaction.md)。

### 2.2 资产扫描复核

同一候选保留前轮失败结果，从 Trivy 官方文档列出的镜像取得并校验新库后复跑 `make check-security`，退出 0。六个凭据范围零命中，锁定依赖 High 0、Critical 0。库的官方时效及复跑参数见[资产基线](../../reports/security-baseline.md#22-复验)。

### 3.4 技术证据交接（课程 SEC-01–07）

在收尾检查提交 `1110729` 上运行 `make check CHANGE=2026-11-04-add-post-async-security-precheck TRIVY_CACHE="$PWD/reports/trivy-cache-import"`，退出 0。严格 OpenSpec 12 项、静态与场景追溯、467 项单元/API、4 项启动和 8 项真实 Compose 通过。对原候选 `4aa4953` 按 2.2 的扫描命令复跑，退出 0；本地可达历史 163 个提交，六个凭据扫描范围零命中，依赖 High 0、Critical 0。前轮失败和分项记录保留。

六份报告均在 Git 版本中可打开。通过 `git check-ignore` 验证私有配置、原始日志、漏洞库和镜像归档仍忽略。已核对评审规范并将复跑入口及 SEC-07 红项写入[安全修复交接](2026-11-04-remediate-security-findings.md#第-8-课预检移交)。课程等价保留在最终验收 1.5，独立真人复验保留在最终验收 4.1，见[复验记录](../../reports/review-01.md)。PR #30 的人工代码评审待执行。

3.4 已交接现有技术证据。1.3 的出站防御测试已通过，授权与发布规则破坏演练仍缺证据，保留未完成。课程与人工验收状态见[预检报告](../../reports/security-precheck.md#13-专项检查复核)。

### PR #31 漏洞库下载复验

提交 `314955a` 的推送检查在仓库门禁步骤退出 2，同一文件树的 PR 合并候选检查通过。公开的作业注释只有退出码。本地运行 `make check CHANGE=2026-11-04-add-post-async-security-precheck`，在 `check-dependencies` 复现 GHCR 漏洞库下载超时及退出 2，命令未进入集成步骤。远端推送检查的原始日志未取得。见[推送检查](https://github.com/WafoeX/CampusClaw-Team/actions/runs/43421763431/job/131873214949)和[PR 检查](https://github.com/WafoeX/CampusClaw-Team/actions/runs/43422033863/job/131874116395)。

三个扫描入口恢复固定版本 Trivy 的默认漏洞库来源顺序。`trivy fs --help` 确认先使用 `mirror.gcr.io/aquasec/trivy-db:2`，再以 `ghcr.io/aquasecurity/trivy-db:2` 为备用。依赖审计仍包含开发依赖，依赖和镜像仍按 High/Critical 阻断，工具错误仍使门禁非零退出。见 [Trivy 0.76 文档](https://trivy.dev/docs/v0.76/guide/configuration/db/#default-locations)。

空缓存复跑确认 Trivy 改从 Google Container Registry 镜像下载。本机容器内下载仍超时，命令退出 2。使用 2.2 复验中按 OCI 摘要校验的有效缓存，`make check-security TRIVY_CACHE="$PWD/reports/trivy-cache-import" SECURITY_ASSETS=reports/security-release-4aa4953 SECURITY_CANDIDATE=4aa4953bd08cf0bb397ecce6416300a41c7c2ad5` 退出 0，六个凭据范围零命中，依赖 High 0、Critical 0。

`make check CHANGE=2026-11-04-add-post-async-security-precheck TRIVY_CACHE="$PWD/reports/trivy-cache-import"` 退出 0。全仓严格 OpenSpec 12 项、静态与场景追溯、467 项单元/API、4 项启动、凭据及锁定依赖扫描和 8 项隔离 Compose 集成均通过。

使用 `project-review` 按 PSC-N02、PSC-F09、SEC-16、TEST-08 和 REV-08 对照三个扫描入口、固定制品、原始失败及 README。接口、业务逻辑、数据库结构和应用性能无变更。扫描工具与门禁差异待小组人工复核。

## 2026-11-19 任务 1.3 专项矩阵与破坏验证

本轮使用 `openspec-apply-change` 读取 proposal、spec、design、tasks，严格状态为 9/10；按 `project-add-tests` 检查 SEC-03/04、TEST-02/04/07/09，并按 `project-review` 核对真实红绿、矩阵和人工边界。基线为 `bda2c32`，工作区只使用合成两班身份和隔离 MySQL/Qdrant。矩阵逐项链接到[安全预检报告](../../reports/security-precheck.md#2026-11-19-专项矩阵与隔离破坏验证)；前轮授权、工具出站、答案、恢复和注入证据均保留原候选归属。

| 手段与对象 | 判据及实际结果 |
| --- | --- |
| 暂移 `TeachingRepository.quiz` 的班级条件，运行 `test_compose.py -k cold_start_and_recovery` | 外班教师洞察须为 404；既有 `teaching_runtime.py:209` 断言失败，pytest 退出 1，1 failed/8 deselected，110.36 秒。随后恢复条件。 |
| 暂跳过 `TeachingService.publish_quiz` 已发布检查，保留新增重复发布断言，再运行同命令 | 重复发布须为 409/1400；新增 `teaching_runtime.py:201` 断言失败，pytest 退出 1，1 failed/8 deselected，112.08 秒。随后恢复检查。 |
| 在正确实现上运行同一隔离用例 | 退出 0，1 passed/8 deselected，151.48 秒，`TEACHING_RUNTIME_OK`，隔离容器和卷清理。 |
| 第一次 `make check CHANGE=2026-11-04-add-post-async-security-precheck TRIVY_CACHE="$PWD/reports/trivy-cache-import"` | 退出 2；静态追溯发现 `PSC-F05` 仍指向已勾选的 1.3，阻止继续运行。将该场景映射到现有预检集成用例；原失败不改写为通过。 |

两处故意破坏的代码已恢复，不进入提交。修正追溯后重跑同一 `make check`，退出 0：全仓严格 OpenSpec 12 项及目标变更校验、Ruff、分层与场景映射、13 个接口清单入口均通过；503 项单元/API、4 项启动、12 项隔离集成与浏览器测试通过。Gitleaks 扫描本地可达历史 208 次提交及工作区均零命中；Trivy 从官方镜像取得漏洞库，`uv.lock` 阻断级漏洞为 0。首次静态失败、两轮破坏红灯和恢复绿灯均保留。跨机器同伴复验仍归项目最终验收 4.1；本会话不能替代人工批准。

七类自审：接口核对跨班洞察 404 与重复发布 409/1400；业务核对发布状态不重复变化；数据库核对班级过滤恢复且仅隔离库受破坏样本影响；公共函数无修改；错误处理核对既有统一业务码；安全核对授权和答案旁路矩阵、秘密扫描；性能仅记录隔离用例耗时，未将其当作容量基准。README、数据字典及生产配置未变；受保护的 OpenSpec 与场景映射变更待小组人工复核。
