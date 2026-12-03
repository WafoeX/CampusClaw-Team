# 项目最终验收任务修订记录

## 变更说明

2026-11-05 用户指定先完成骨架 3.2/4.2、认证资料 4.3，将需要人工的工作集中到全部功能完成后，并授权完善后续测试 change。使用 `openspec-update-change` 更新既有 proposal/design/tasks：新增 1.3 人工代码与方案复核、1.4 课程专项复验、2.6 认证页面、2.7 资料操作、2.8 骨架交接；补齐候选、合成身份、预期/实际、副作用、人员与证据字段，明确失败归属及换候选复验。

人工复核在所有交付功能及自动化齐备后、候选冻结前完成；正式功能走查在第 10 课 5.1 冻结后执行。实际代码评审仍是合并前提，源实现任务勾选不等于批准。此变更只组织验收，不改变业务规格，沿用原 skip_specs。

## 验证记录

读取根入口、README、两上游变更完整规划、既有最终验收 proposal/design/tasks 及评审规范；以 `project-review` 对照上游责任和第 10 课冻结时序。实际自动化结果在[骨架证据](2026-11-04-add-skeleton.md#2026-11-05-任务-32-与-42-收尾)和[认证资料证据](2026-11-04-add-class-auth-material-ingest.md#2026-11-05-任务-43-实现交付收尾)；不计作本变更人工验收结果。

## 评审结论

本次仅交付可审阅测试计划，所有人工任务未执行，候选尚未冻结，人员待小组指定。约束文件修订按用户授权调整调度与任务细节，人工复核仍待最终验收 1.3，不自填批准。

最终文档自检：`UV_CACHE_DIR=/private/tmp/campusclaw-uv-cache make check-static`、`git diff --check` 和本轮 Markdown 相对文件链接核验均退出 0；全部活动变更 12 项严格校验通过。两上游 apply 状态分别为 9/9、10/10、`all_done`，这是实现任务状态；人工复核及归档仍未发生。

2026-11-05 后续按用户要求进一步集中所有真人测试、安全课程独立复验与三人试用，修正为技术验证后冻结候选、随后统一人工执行，替代前述冻结前先做人工复核的调度。课程来源、依赖审计及真实文档验证见[本轮跨变更审计](2026-11-05-audit-openspec-workflow.md)，尚无新人工结果。

## 2026-12-02 PR #86 门禁复验

[PR 检查 46860351848](https://github.com/WafoeX/CampusClaw-Team/actions/runs/46860351848) 在 DAB-N01 观察到 65 次审计写入，断言预期 60 次。该用例要求所有请求在同一固定窗口内，原夹具使用实际单调时钟。在仅含模拟仓储的 HTTP 用例中，让默认预算时钟跨过窗口边界，修复前复现相同的 65/60 失败。修复沿用 DAB-N02 集成用例的做法，仅在创建测试客户端时向真实预算对象注入固定时钟。同一复现条件下复测通过。DAB-B02 继续用可推进时钟单独验证窗口切换，原有 403、请求 ID、事务和限额断言全部保留。

[分支检查 46860032880](https://github.com/WafoeX/CampusClaw-Team/actions/runs/46860032880) 在镜像扫描阶段检出 BusyBox 高危项 CVE-2026-140044，14 项集成测试准备失败。应用和 MCP 共用的 Dockerfile 采用 [PR #85 已验证的补丁](https://github.com/WafoeX/CampusClaw-Team/commit/df5d617360bdebe27a53e6ee58e3d031829dcd4d)，将 busybox、busybox-binsh 和 ssl_client 固定为 1.37.0-r31。已核对两条分支的 Dockerfile 逐字节一致。

本机执行 `make check-static check-test` 退出 0，含 621 项单元/API、4 项启动检查。`project-add-tests` 和 `project-review` 对照 DAB-01 规格、测试/安全/部署/评审规范、应用装配、两份故障日志及实际复测；镜像门禁继续使用仓库既有 Trivy 断言。检索题集 v2 的 SHA-256 复核为 `2cf1106d5092e62a9325a1991339be19bf7a7a04d99acfc677961afa91529300`。负责人对题集的决定及正式候选效果评测分别留证。

## 2026-12-03 候选交接核查

本轮以 openspec-apply-change 读取最终验收 proposal、design、tasks，严格校验通过。按 project-review 核对 AGENTS、README、测试、安全、部署、AI 应用与评审规范，对照主干提交、各 PR 的评审记录、门禁和本机实际制品。最终验收 1.1、1.2 的输入见[本轮运行记录](../../reports/delivery-runtime.md#6503c13-主干候选复验)，1.4 的历史证据和 CK-F06 本轮红绿复测见[课程记录](../lesson-07/acceptance.md#2026-12-03-最终验收-14-核对)。2.4 的题集原始字节已经核对，负责人在本次会话确认冻结，并同意通过项目配置的网关执行三模式评测。[题集决定](../eval/retrieval-acceptance-v2/README.md)

### 合入与评审记录

沿 `6503c13` 主干第一父链取得 84 个标准 PR 合并提交。按 PR 编号读取 GitHub review，再以合并时的分支末提交查询 PR 事件检查。83 个 PR 存在 Approved 记录。82 个对应末提交查到成功的 PR 工作流，另 [PR #84 的同提交 push 门禁](https://github.com/WafoeX/CampusClaw-Team/actions/runs/46934937825)通过。早期骨架提案 [PR #2](https://github.com/WafoeX/CampusClaw-Team/pull/2) 没有 review 或 PR 事件运行，作为历史流程缺项由骨架及第 7 课记录承接。当时的提案早于运行门禁。计数描述实际提交的 review，不能据此推断每条批准均在最终修订后作出。逐项查询结果在本机 `reports/freeze-6503c13/pr-audit.json`。

主干[本次 CI](https://github.com/WafoeX/CampusClaw-Team/actions/runs/47013855552)的完整门禁、安全门禁和候选构建均成功。课程等价确认、独立复核、真人试用及最终签署继续按原任务收集。2026-12-03 用户确认目前没有这些记录。

在主干门禁和 690.30 秒告警演练完成后，负责人确认“确认冻结并启动人工验收”。新候选输入已同步至第 10 课 5.1、走查表头和根报告。1.1 核对交付及评审缺项，1.2 以固定制品实际启动、迁移、就绪及烟测留证，本轮勾选两项。现有异步教学 6.1、6.2 为条件式后台索引选做，纳入本轮的索引入口仍按同步构建验收。其余真人项目继续保留实际状态。

验收记录自检：`make check-static CHANGE=2026-11-04-project-final-acceptance`、`git diff --check` 退出 0。首批文档新增的 35 个相对文件链接目标全部存在。三份评审与高风险三查均已跟踪，私有配置、原始回答及镜像归档由忽略规则覆盖。小组人工复核待执行。
