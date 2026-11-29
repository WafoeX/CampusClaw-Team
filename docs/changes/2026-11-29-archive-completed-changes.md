# 2026-11-29 已完成 OpenSpec 归档整理

## 变更说明

本变更在 PR #79 经真实评审并合入 `main` 后，从合并提交 `ae30d2e` 建立独立分支，按依赖顺序把已完成且已有合并、评审与证据的增量规格同步到主规格，再移动到 `openspec/changes/archive/`。未完成的三个变更保持活动状态。`establish-project-standards` 虽然任务全部勾选，但 PR #1 仍为 `REVIEW_REQUIRED`，既有证据也明确人工评审未发生，因此本轮不归档。

## 技能调用记录

| 技能 | 输入与读取 | 动作 | 结果 |
| --- | --- | --- | --- |
| `openspec-archive-change` | 仓库、逐项变更名、`instructions archive`、`status --json`、proposal/design/spec/tasks | 核对工件、任务、delta spec、主规格和归档目标，逐项同步后移动目录 | 完成；16 项符合条件的完成变更已按六个依赖组归档 |
| `openspec-sync-specs` | `artifactPaths.specs.existingOutputPaths` 与每项 `instructions specs --json` | 将 ADDED/MODIFIED 条款智能合并到 `openspec/specs/`，同步后逐能力比对 | 完成；主规格由 1 项增至 26 项，未复制 delta 操作标题到主规格 |
| `project-review` | 本变更差异、AGENTS、README、安全及评审规范、实际命令 | 核对范围、链接、证据、门禁和人工批准边界 | 完成自检；不替代本 PR 的人工批准 |
| `project-add-tests` | 纯文档/OpenSpec 归档整理 | 未补业务测试；本轮不改变运行行为 | 不适用，理由为仅同步规范、移动历史规划和修复文档链接 |
| `project-prompt-eval` | 模型、提示词、检索参数变化核对 | 未执行模型评测 | 不适用，本轮不改变模型、提示词或检索参数 |

## 验证记录

| 归档组 | 同步与归档 | 实际验证 | 结果 |
| --- | --- | --- | --- |
| 骨架与认证资料 | 创建 `skeleton-access`、`skeleton-check`、`skeleton-runtime`、`class-auth-material-ingest` 四项主规格；归档两个已完成变更；修复 README、课程文档和活动变更引用 | `openspec validate --specs --strict`；逐文件规范化差异比对；`openspec validate --all --strict`；`make check-specs`；`git diff --check` | 通过；主规格 5 项通过，全仓 23 项通过 |
| 可追溯检索 | 完整合并 `CA-04`，保留原场景并增加索引撤销、清理补偿和并发场景；创建章节、索引、检索、资料问答四项主规格；归档检索变更并修复上下游链接 | `openspec validate --specs --strict`；逐能力规范化差异比对；`openspec validate --all --strict`；`make check-specs`；`git diff --check` | 通过；主规格 9 项通过，全仓 26 项通过 |
| 流式助手与受控 MCP | 创建应用、技能、私有流式会话、反馈、连接器、工具对话、MCP 服务、工具审计八项主规格；依次归档两个变更并修复活动安全变更及历史证据链接 | `openspec validate --specs --strict`；八项逐文件规范化差异比对；`openspec validate --all --strict`；`make check-specs`；`git diff --check` | 通过；主规格 17 项通过，全仓 32 项通过 |
| 安全与工程门禁 | 创建安全预检、安全修复、场景追溯、共享限流四项主规格；按预检→修复顺序归档，并归档限流追溯及无 delta spec 的 API 安全审查；修复活动异步任务和既有归档链接 | `openspec validate --specs --strict`；四项逐文件规范化差异比对；`openspec validate --all --strict`；`make check-specs`；`git diff --check` | 通过；主规格 21 项通过，全仓 32 项通过 |
| 学生界面刷新 | 创建 `student-interface-theme` 主规格，归档界面刷新变更；活动变更未发现指向旧目录的相对链接 | `openspec validate --specs --strict`；规范化差异比对；`openspec validate --all --strict`；`make check-specs`；`git diff --check` | 通过；主规格 22 项通过，全仓 32 项通过 |
| 教学闭环能力 | 核对 PR #74、#76、#77、#78 均为 `MERGED` 且 `APPROVED`；创建拒绝审计预算、教师改分、错题讲解和异步正式交卷四项主规格，归档对应变更并修复证据入口 | `gh pr view`；`openspec validate --specs --strict`；四项规范化差异比对；`openspec validate --all --strict`；`make check-specs`；`git diff --check` | 通过；四项实现均已合入主干并经真实批准；主规格 26 项通过，全仓 32 项通过 |
| 验收环境与就绪整理 | 核对两项均声明 `skip_specs: true` 且不改变业务行为；PR #73、#75 均为 `MERGED` 且 `APPROVED`；归档完整隔离预验收环境与最终验收就绪变更 | `gh pr view`；逐项 `openspec status --json` 与工件复核；`openspec validate --all --strict`；旧活动路径检索；`make check-specs`；`git diff --check` | 通过；无需同步主规格；归档后全仓 30 项严格校验通过 |

### 最终结构与链接核查

- `openspec list` 只保留四项活动变更：三个真实未完成项分别为 15/17、9/14、0/21；`establish-project-standards` 虽显示任务完成，但 PR #1 当前为 `MERGED / REVIEW_REQUIRED`，因此不归档。
- `openspec/changes/archive/` 现有 17 项，其中 16 项由本轮新增，另 1 项为原有 `2026-11-19-add-teaching-job-audit`；主规格现有 26 项。
- 本地 Markdown 链接检查首轮因 `git ls-files` 对中文路径输出引号转义而在读取阶段失败，未形成链接结论；改用 NUL 分隔读取后发现 23 个归档层级变化造成的相对链接缺失，修复后复跑实际检查 566 个本地链接，缺失 0。
- README、第 7 课证据入口和最终验收就绪表已更新到主干基线 `ae30d2e`，只记录 OpenSpec 目录归档事实；课程人工验收、真实标签、候选冻结及真人结果仍保持未执行。

## 评审结论

16 项归档、主规格同步、状态文档与本地链接整理已完成；三个未完成变更及缺人工批准的 `establish-project-standards` 保持活动状态。本文只记录助手自检，不构成人工批准。最终 `make check`、`make check-security`、远端 PR 和 CI 状态在实际执行后追加。
