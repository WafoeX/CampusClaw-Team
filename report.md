# CampusClaw 项目验收报告

2026-12-03，负责人确认以主干 `6503c13` 和本机两份 arm64 镜像启动最终人工验收。第 10 课完成 13/14 项，最终验收完成 15/21 项。四项技能与 H5 四步的业务走查已完成交接。2026-12-04，验收负责人 ricemin0216 已签署冻结候选“暂不通过、暂不发布”。课程独立同伴复验仍待补。[5.2 交接矩阵](reports/acceptance-matrix.md#第-10-课-52-业务走查交接) · [冻结清单](reports/candidate-checklist.md#6503c13-已冻结) · [最终验收任务](openspec/changes/2026-11-04-project-final-acceptance/tasks.md)

| 验收项 | 已有结果及待办 |
| --- | --- |
| 制品和运行 | 主干双门禁及候选构建通过。固定应用和 MCP 镜像各扫描到 High/Critical 0 项。九服务两轮烟测共 37 个请求，持久平均分均为 5。三技能在真实时间内触发并恢复，面板活动告警归零。[运行证据](reports/delivery-runtime.md#6503c13-主干候选复验) |
| 检索与问答 | 负责人确认冻结 34 题，含 10 道无答案题。102 组真实评测完成，三种模式均正确拒答 10/10；两道同义问法共 6 次返回 502，两名 AI 独立裁决一致，关键词依据充分率 87.50%，向量、混合各 91.67%。后继提交 `38900e0` 的关键词 Hit@5 为 24/24，定向问答覆盖七组原失败及四组对照，11/11 通过。[实测指标及差距](docs/eval/2026-12-03-retrieval-acceptance-v2.md) [题集及决定](docs/eval/retrieval-acceptance-v2/README.md) |
| 业务走查与课程差异 | 三名子智能体已完成教学闭环、会话、资料恢复、降级和桌面/390px 走查。冻结版本的两项教学引导未达到质量判据。后继版本在两道采样题均通过错题讲解，抽红题的关键词首问仍缺依据；同题混合检索通过。课程等价意见待提供。[后继真实模型复测](docs/eval/2026-12-03-bounded-skills-v9.md)[人工走查卡](reports/manual-acceptance.md) · [差异与责任](reports/final-acceptance-readiness.md#课程差异逐项判定) |
| 独立机器及真实试用 | 同一冻结提交已在 GitHub 托管的 x86_64 机器与本机 arm64 分别验证，课程要求的另一成员复验待登记。负责人确认 3/3 名真实使用者均完成试用，逐人已归档，汇总无新增问题。[第 7 课记录](docs/lesson-07/acceptance.md) · [试用汇总确认](reports/feedback.md#2026-12-04-真实试用汇总确认) |
| 评审与风险 | 指定审阅人 lezhonglezhong 接受最终验收 1.3；两项自动化发现均有失败与修复记录。[第四份复验](reports/review-04.md)。[负责人签署记录](reports/manual-acceptance.md#冻结候选的负责人签署)。[独立复核交接](reports/review-01.md) · [队列采样修复](reports/review-02.md) · [登录错误处理修复](reports/review-03.md) · [并发](reports/risk-concurrency.md) · [事务](reports/risk-transaction.md) · [授权](reports/risk-authz.md) |
