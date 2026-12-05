# 第 10 课 5.1 候选准备清单

## 827a6ff 已冻结

2026-12-04，用户确认以 Tencent 小组测试环境为当前冻结候选，供项目验收与后续复测。运行源码为 `827a6ff44cc9b7f90796b5280cc7b4e3932753a1`。公网 HTTPS `/health` 返回 `ready`，MySQL 和 Qdrant 均就绪，运行版本与服务器源码归档一致。部署使用独立 Compose 项目 `campusclaw-team-test`、两班合成账号及独立数据卷，私有配置由部署账号保管。

| 制品 | Tencent 运行镜像 ID |
| --- | --- |
| 应用 `linux/amd64` | `sha256:bdca08097b98c24edddd1cf967eecdff36d03484ddabd0a07445c0ceda9006ab` |
| MCP `linux/amd64` | `sha256:65343f18125d54d87c57f29c3ddb11eb33e7ca4ebc72904f267bdbd3205b35fb` |

主干同提交的双门禁、制品构建和独立冷启动通过。Tencent 使用上表所列的本地构建导入制品，部署时两镜像的严重度及秘密扫描通过。部署合成烟测覆盖 19 项请求。已知异步 AI 出题请求受理后任务未完成，Worker 调用模型时报 `UsageCapture` 缺少 `on_cancel`。该项待修复并复测，终验结论及发布签署待评定。小组汇总实操及 CI 证据分别归档。[实操确认](manual-acceptance.md#2026-12-04-本轮测试汇总确认) · [技术对照](review-01.md#2026-12-04-小组实测版本-827a6ff-的技术对照) · [主干 CI](https://github.com/WafoeX/CampusClaw-Team/actions/runs/47269601157)

## 6503c13 已冻结

2026-12-03，验收负责人在本次会话确认“确认冻结并启动人工验收”。统一源码为 `6503c138d4c28fb5bc522129bbc2fe189c0d89f0`，本机 arm64 应用为 `sha256:dc316eca14ad24360f81639f0d2a04a1c168143d21b5934129da9b0098379379`，MCP 为 `sha256:e89402902e8d194268a65d89f96476b037955401e58cd167e74df483eb2a9c25`。教学和面板沿用本机 8444、9443 端口，两班合成数据、26 键运行配置与负责人沿用既有清单。正式检索章节单独使用冻结的 32 段合成材料。归档指纹、各运行容器和同制品复验见[运行记录](delivery-runtime.md#6503c13-主干候选复验)。下文为历次决定。

## 773be98 已冻结（2026-12-02 负责人确认）

2026-12-02，主干 `773be98e25d51a18bb9ae1f83cbd63293536dfa3` 通过双门禁、制品构建、本机九服务烟测及告警送达与恢复。拟冻结的本机 arm64 应用镜像 ID 为 `sha256:a5a0e24fa63270ede88590df1b921d84d94eb34966214a2d685c017b63a59c17`，MCP 为 `sha256:aea4a2699cb794443d392d5aa0f51f3c03d3d0aafeaf2a7a3a02539aa18bf5c3`。制品归档校验和、运行容器 ID 核对及扫描记录见[补丁候选复验](delivery-runtime.md#773be98-主干补丁候选复验)。

拟验收平台为本机，教学入口为 `https://localhost:8444`，告警面板为 `https://localhost:9443`。沿用下文的两班合成数据、26 键私有配置和人员分工，已核对模型别名、维度及检索阈值。**冻结决定已于 2026-12-02 由验收负责人 ricemin0216（用户本人）作出**：确认冻结 `773be98` 及本清单中的两份本机镜像，作为第 10 课及项目最终人工验收版本，启动最终人工验收。第 10 课 11/14，最终验收 0/21。

## 2026-12-02 安全复验阻断与补丁候选

PR #83 在相同基础镜像上扫描出 OpenSSL 3.5.9 的四条 High 命中，原冻结候选 `040f079` 使用同一基础镜像。2026-12-01 的冻结决定保留，但旧绿灯不能覆盖新发现的漏洞。补丁将构建及运行层的 `libcrypto3`、`libssl3` 固定升级到 `3.5.10-r0`，会产生不同制品；正式人工验收须等待补丁的双门禁、制品追溯及验收负责人重新固定候选。补丁修复不代表已更换本机验收环境或已确认新的冻结决定，详见[修复与复测证据](../docs/changes/2026-11-04-define-lesson-10-acceptance.md#2026-12-02-pr83-镜像漏洞修复)。

## 修复源码040f079（2026-12-01已冻结）

已冻结源码为 `040f079c824d2da65312fee4f8e7139c39e59588`，已推送[PR #81](https://github.com/WafoeX/CampusClaw-Team/pull/81)。修复为测试浏览器增加独立可写XDG配置/缓存目录；原远端Crashpad失败已有实际日志，页面、安全、TLS断言及全部门禁保留。[PR CI 46663457863](https://github.com/WafoeX/CampusClaw-Team/actions/runs/46663457863)和[分支CI 46663445395](https://github.com/WafoeX/CampusClaw-Team/actions/runs/46663445395)的完整双门禁及自动构建均成功。源码040f079的本机及远端制品、690.36秒连续告警、九服务冷启动与19请求烟测通过，详见[最新候选证据](delivery-runtime.md#040f079-浏览器修复后的交付候选)。配置、两班合成数据、模型别名及人员沿用下表；技术输入已齐备。**冻结决定已于 2026-12-01 由用户作出**：同意冻结 `040f079` 作为第 10 课及项目最终人工验收版本，制品、配置和数据以本清单及对应运行记录为准，验收设备与平台使用本机。

## 后继源码029a848（历史）

此前源码 `029a8485bcfb6dd0ae41c90596c592816f2c997b` 的本机镜像、九服务冷启动、19请求烟测和690.37秒演练通过，触发/恢复回执0.979431/1.110227秒。但[CI 46656944690](https://github.com/WafoeX/CampusClaw-Team/actions/runs/46656944690)两次attempt仍因Linux浏览器启动失败而阻断构建，不能冻结；本轮换候选502及冷启动恢复见[历史候选复测](delivery-runtime.md#029a848-后继候选与冷启动复验)。

正式规则已由用户确认，4.1已完成。5.1的冻结决定已于 2026-12-01 由用户基于完整新候选输入作出，独立复验由用户本人担任；真人业务/体验、独立机器、真实模型评测与课程口径确认仍交最终验收。本清单没有代填人工观察或合并批准。

## 2026-12-01 固定配置与评测人员

以下为最新源码040f079的固定输入，人员、配置和合成数据定义沿用本轮确认。29f7ff7首轮本地成功与远端失败均保留在[运行证据](delivery-runtime.md#2026-12-01-连续告警与候选复验)，不能当作最终候选的远端成功。

| 固定项 | 本轮实际输入 |
| --- | --- |
| 验收负责人 | ricemin0216（用户于2026-12-01后续明确更新） |
| 独立复验同伴 | 用户本人（同次指定）；仍须实际从干净目录复验并留记录 |
| 告警负责人 | 用户本人；本机收件与面板已配置并实测 |
| 源码与制品 | `773be98` 完整提交及本机 arm64 镜像摘要见页首「773be98 已冻结」与[补丁候选复验](delivery-runtime.md#773be98-主干补丁候选复验)；040f079 历史记录保留 |
| 应用入口 | `https://localhost:8444`，九服务已启动、探针就绪；本机可访问，跨机器复验需在独立机器依README创建自己的环境 |
| 告警入口 | `https://localhost:9443`；690.36秒实际演练，firing/resolved回执分别0.582715秒、0.718646秒，活动告警0 |
| 运行配置 | 本克隆 `runtime/acceptance/config.json` 26键，根 `.env.example` 27键；秘密仅私有环境，键集合见下 |
| 模型配置 | `CHAT_MODEL=course-chat`、`EMBEDDING_MODEL=course-embedding`、维度2048、检索阈值0.449357；这里只固定网关配置别名，不冒充底层模型快照或真实质量通过 |
| 合成数据 | `seed_demo_accounts` 的A/B班各一师一生；`smoke_acceptance`增加本轮合成资料、题目及测验，19请求、正式提交幂等与持久平均分5；无真实学生数据 |
| 账号与秘密 | `demo_a_teacher`、`demo_a_student`、`demo_b_teacher`、`demo_b_student`；口令仅在私有配置的 `CAMPUSCLAW_SEED_PASSWORD`，面板口令独立 |
| 未执行 | 真人业务/体验、独立机器、真实模型评测与课程口径确认、代码合并评审；均交最终验收，不伪造结果 |

运行配置26键：`APP_BUILD_REVISION`、`APP_HOST_PORT`、`APP_PUBLIC_ORIGIN`、`CAMPUSCLAW_SEED_PASSWORD`、`CHAT_API_KEY`、`CHAT_BASE_URL`、`CHAT_MODEL`、`DEMO_GID`、`DEMO_UID`、`EMBEDDING_API_KEY`、`EMBEDDING_BASE_URL`、`EMBEDDING_DIM`、`EMBEDDING_MODEL`、`MCP_SERVICE_NETWORK`、`MCP_SERVICE_TOKEN`、`MYSQL_DATABASE`、`MYSQL_HOST`、`MYSQL_PASSWORD`、`MYSQL_PORT`、`MYSQL_ROOT_PASSWORD`、`MYSQL_USER`、`QDRANT_API_KEY`、`QDRANT_URL`、`RETRIEVAL_MIN_SCORE`、`TEACHING_JOBS_ENABLED`、`TOOL_PRACTICE_SIGNING_KEY`。告警服务另有 `ALERT_OWNER`、`ALERT_PANEL_URL`、`ALERT_RECEIVER_URL`、`ALERT_RECEIVER_TOKEN`、`ALERT_PANEL_PASSWORD`、`ALERT_DATA_DIR`、`SSL_CERT_FILE` 七键；证书/私钥和配置均被Git忽略。

正式规则确认已完成：用户于2026-12-01在本会话明确“确认沿用现有规则”，即五分钟窗口至少20次、错误率严格大于1%持续五分钟、15秒评估、120秒回执。此前[PR #50](https://github.com/WafoeX/CampusClaw-Team/pull/50)的代码批准明确保留正式阈值待评审，本次依据新确认收口4.1，不倒填历史批准。5.1的冻结决定已于 2026-12-01 由用户作出；真人结果不作为冻结前置。

## 2026-11-28 本轮候选状态

主干盘点基线为 `e2ada0d`，本轮新候选未冻结。下方 `a0dd0a0`、CI 与镜像摘要为历史固定输入，不包含其后的安全、界面、教师改分、错题讲解、正式交卷及审计关联，不能直接用于本轮全部功能的正式验收。先按[剩余事项表](final-acceptance-readiness.md)关闭技术前置，再记录新候选的完整提交、双门禁与构建运行、两个镜像摘要、完整配置键集合、合成数据和模型信息；尚无结果不填占位摘要。

候选题和正式交卷任务均已具备受理、终态及任务 ID 审计关联；4.3 自动化技术项完成。课程语义结论和真人试用仍归最终验收，4.1 正式告警收件仍阻断 5.1。

本清单为 [L10-F01](../openspec/changes/2026-11-04-define-lesson-10-acceptance/specs/lesson-10-acceptance/spec.md) 的 5.1 输入：核对前四组技术任务，固定唯一候选的提交、镜像摘要、配置和数据，并登记未执行的真人项。冻结决定与评测人员指定由验收负责人作出，本清单只提供核对与固定输入，不构成冻结或合并批准。

## 前四组任务逐项核对

| 任务 | 勾选 | 状态与依据 |
| --- | --- | --- |
| 1.1 盘点与可追溯矩阵 | [x] | 完成。矩阵见 `reports/acceptance-matrix.md`，`scripts/scenario_trace.py` 核实现有规格场景与用例绑定。 |
| 1.2 四技能测试入口 | [x] | 完成；教师改分 PR #76、独立错题讲解 PR #77 和正式交卷 PR #78 已合入。真实模型质量归最终验收。 |
| 2.1 双门禁 | [x] | 完成，PR #58 已合入；2026-11-19 管理员（WafoeX）将 `make check-security` 加入 main 必需状态检查，与 `make check` 并列为主干准入。 |
| 2.2 七类自审 | [x] | 完成。各变更证据的自审与交接表见 `docs/changes/` 对应记录。 |
| 2.3 红绿演练 | [x] | 完成。改坏、阻断与恢复记录见 `reports/gate-red-green.md`。 |
| 3.1 制品、容器与迁移 | [x] | 完成。镜像无源码/构建工具/秘密、缺配置与停库阻断证据见 `reports/delivery-runtime.md`。 |
| 3.2 推送后自动门禁与构建 | [x] | 完成。运行编号、源提交、镜像标签与摘要、运行版本见 `reports/delivery-runtime.md` 及下方固定输入。 |
| 4.1 告警（L10-N05、L10-F05） | [x] | 2026-12-01：用户确认正式规则，040f079三个技能实际690.36秒演练、面板、触发/恢复送达及503重试反例均通过。[最新取证](delivery-runtime.md#2026-12-01-连续告警与候选复验) |
| 4.2 压测（L10-N06、L10-F06） | [x] | 完成。两轮同口径数据、改进与饱和点见 `reports/bench.md`。 |
| 4.3 H5 四步回归（L10-N07、L10-F07、L10-F08） | [x] | `58cb77c` 于 2026-11-28 在隔离 Chromium/MySQL 通过（1 项、148.93 秒）：同源 Cookie、明确来源、正式交卷 202/三态、受理与终态七列审计、跨班空结果均已验证。三名真实使用者试用与反馈归最终验收 4.5。 |

## 历史固定输入（a0dd0a0，非本轮候选）

- 候选提交：`a0dd0a04a0b968c354e79d97ff67d74b87464fb8`（PR #59 合并提交；其后 PR #60 为纯文档，代码与镜像不变）。
- 门禁 CI 运行：`44506786210`，main 分支，`make check`、`make check-security`、`Build candidate images` 三任务全部成功；验证 JSON 记录 `source_revision` 与 `running_revision` 均为 `a0dd0a04a0b968c354e79d97ff67d74b87464fb8`、`ci_run_id` 为 `44506786210`、`http_status` 就绪检查在场。
- 镜像标签与摘要：
  - `campusclaw-skeleton:a0dd0a04a0b968c354e79d97ff67d74b87464fb8` = `sha256:46ca3f7c4d06bbb939a88a8cfe866c89cf0c731bac434b1ff1f3a55e9f3286cb`
  - `campusclaw-mcp:a0dd0a04a0b968c354e79d97ff67d74b87464fb8` = `sha256:4cbe1687a4a28b4c7df555e05ed799b6e08f0dddcc0105f2a0116dfb56d1536a`
- 配置：`.env.example` 共 24 个键（MySQL 4、Qdrant 1、应用 3、嵌入 4、对话 3、检索 1、演示身份 3、数据留存 1、MCP 2、工具 2）。
- 数据：演示数据由 `app/adapters/auth_repository.py` 的 `seed_demo_accounts`（第 165 行）合成两班演示账号，无真实用户数据。
- 准入：main 必需状态检查为 `make check` 与 `make check-security` 双门禁（2026-11-19 起）。

## 告警交付已收口与冻结决定

4.1于2026-12-01完成：负责人、本机通道、正式规则确认及源码040f079的实际时间技术取证均齐备。5.1的源码、制品、配置、数据和人员已整理；**冻结决定已于 2026-12-01 由用户作出**：同意冻结候选 `040f079` 作为第 10 课及项目最终人工验收版本，制品、配置和数据以本清单及对应运行记录为准，验收设备与平台使用本机；人工业务走查、独立复验及真实用户试用按[剩余事项表](final-acceptance-readiness.md)继续执行。具体证据见[连续演练](delivery-runtime.md#2026-12-01-连续告警与候选复验)。

## 冻结后统一执行的真人项

| 项 | 去向 |
| --- | --- |
| Cookie/Swagger、评分写入及已实现 H5 审计的课程语义结论 | 最终验收 1.5 |
| 5.2 跨功能主路径、失败与边界的人工走查 | 最终验收 1.3 |
| 5.3 另一人干净目录独立启动与四步复验 | 最终验收 4.4 |
| 5.4 评审记录核对与签署 | 最终验收 |
| 三名真实使用者试用、手机人工走查与反馈 | 最终验收 4.5 |
| 教学意图、资料与检索、安全负责人人工复核 | 最终验收对应任务 |

## 冻结判定（2026-12-01 历史决定，当前安全状态见页首）

- 评测人员指定与冻结决定由验收负责人作出；2026-12-01 用户已作出冻结决定：候选 `040f079`，验收设备与平台使用本机。冻结只允许启动人工验收，不代表已批准合并或最终通过。
- 5.1 于 2026-12-01 收口并勾选；真人业务走查、独立复验及真实用户试用仍按[剩余事项表](final-acceptance-readiness.md)执行。
