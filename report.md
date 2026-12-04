# CampusClaw 项目验收报告

2026-12-03，负责人确认以主干 `6503c13` 和本机两份 arm64 镜像启动最终人工验收。第 10 课完成 13/14 项，项目最终验收完成 18/21 项。四项技能与 H5 四步的业务走查已完成交接。2026-12-04，验收负责人 ricemin0216 已签署冻结候选“暂不通过、暂不发布”。[5.2 交接矩阵](reports/acceptance-matrix.md#第-10-课-52-业务走查交接) · [冻结清单](reports/candidate-checklist.md#6503c13-已冻结) · [最终验收任务](openspec/changes/2026-11-04-project-final-acceptance/tasks.md)

2026-12-04，用户确认本轮实操使用 Tencent 测试版本 `827a6ff`，已完成且无问题，4.1–4.4 按项目集中确认方式入档。第 7 课专项、课程方差异判定和第 10 课冻结候选的独立走查仍按对应课程要求核对。[本轮确认](reports/manual-acceptance.md#2026-12-04-本轮测试汇总确认) · [取证入口](reports/final-acceptance-readiness.md#剩余事项的取证入口)

| 验收项 | 已有结果及待办 |
| --- | --- |
| 制品和运行 | 主干双门禁及候选构建通过。固定应用和 MCP 镜像各扫描到 High/Critical 0 项。九服务两轮烟测共 37 个请求，持久平均分均为 5。三技能在真实时间内触发并恢复，面板活动告警归零。[运行证据](reports/delivery-runtime.md#6503c13-主干候选复验) |
| 检索与问答 | 冻结候选 102 组真实评测的关键词依据充分率为 87.50%，向量和混合均为 91.67%，三种模式均正确拒答 10/10。后继 `5977446` 的同题集 102 组复验中，三模式均为 24/24 依据充分、10/10 正确拒答。[冻结评测](docs/eval/2026-12-03-retrieval-acceptance-v2.md) · [后继三模式实测](docs/eval/2026-12-03-retrieval-acceptance-v2.md#2026-12-04-后继-v9-向量与混合全量复测) |
| 业务走查与课程差异 | 三名子智能体已完成教学闭环、会话、资料恢复、降级和桌面/390px 走查。冻结版本的两项教学引导未达到质量判据。后继版本在两道采样题均通过错题讲解，抽红题的关键词首问仍缺依据；同题混合检索通过。课程等价意见待提供。[后继真实模型复测](docs/eval/2026-12-03-bounded-skills-v9.md)[人工走查卡](reports/manual-acceptance.md) · [差异与责任](reports/final-acceptance-readiness.md#课程差异逐项判定) |
| 独立机器及真实试用 | 同一冻结提交已在 GitHub 托管的 x86_64 机器与本机 arm64 分别验证，课程要求的另一成员复验待登记。负责人确认 3/3 名真实使用者均完成试用，逐人已归档，汇总无新增问题。[第 7 课记录](docs/lesson-07/acceptance.md) · [试用汇总确认](reports/feedback.md#2026-12-04-真实试用汇总确认) |
| 评审与风险 | 指定审阅人 lezhonglezhong 接受最终验收 1.3；两项自动化发现均有失败与修复记录。[第四份复验](reports/review-04.md)。[负责人签署记录](reports/manual-acceptance.md#冻结候选的负责人签署)。[独立复核交接](reports/review-01.md) · [队列采样修复](reports/review-02.md) · [登录错误处理修复](reports/review-03.md) · [并发](reports/risk-concurrency.md) · [事务](reports/risk-transaction.md) · [授权](reports/risk-authz.md) |
