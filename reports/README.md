# 第 11 课教师查证索引

[独立提交报告](../report.md)包含六节正文、成员分工和演示录屏栏。[详细核查报告](../docs/changes/2026-12-05-lesson-11-report.md)保留历次检查的候选、方法、结果和评分缺口。课程复核的工程基线是 PR #94 合入后的主干 `79a7696`。[课程评分细则](https://devops.hello1023.com/课件/第11课-课件-展示与复盘/index.html) · [固定提交](https://github.com/WafoeX/CampusClaw-Team/commit/79a76967b44dae04d201be93d454a0131a6dcdce)

| 课程项 | 教师可以核查什么 | 证据入口 |
| --- | --- | --- |
| 1　用户与问题（10 分） | 学生从回答回到本班讲义，教师从测验查看提交与成绩。 | [师生操作指南](../docs/user-guide.md) |
| 2　AI 协作与核查（20 分） | 七类自审分别用什么判据；工程门禁如何逐模块卡住覆盖率，如何按列表 API 的实际延迟和吞吐卡住性能。 | [七类规则](../AGENTS.md) · [门禁入口](../Makefile) · [覆盖率与压测记录](../docs/changes/2026-12-06-lesson11-quality-gates.md) · [实测数据](bench.md) |
| 3　审核记录（25 分） | 两项自动化发现各有首次失败、修复和可直接复跑的用例。第三项有同伴提出的需求、补测提交及批准记录。 | [空队列被误报为未采样](review-02.md) · [无效口令被误报为服务故障](review-03.md) · [SQL 快而列表慢时应阻断](review-05.md) |
| 4　高风险三查（25 分） | 八人交卷后成绩数是否恰为八；重复投递是否只有一份结果；另一班能否看到资料或引文。三份记录注明实测候选及判据。 | [并发](risk-concurrency.md) · [事务](risk-transaction.md) · [权限](risk-authz.md) |
| 5　门禁与演示（20 分） | PR #42 让检查先红，再恢复并合入。主干两个作业可查步骤与退出状态。录屏链接待小组填写。 | [红绿演练](gate-red-green.md) · [失败轮](https://github.com/WafoeX/CampusClaw-Team/actions/runs/44030607570) · [恢复轮](https://github.com/WafoeX/CampusClaw-Team/actions/runs/44030820957) · [工程与安全两道门禁](https://github.com/WafoeX/CampusClaw-Team/actions/runs/47755541014) |
| 6　返工复盘（课堂必讲） | 场景挂错为什么导致门禁退出 2，以及 11 分钟的重跑窗口如何从日志得出。 | [返工索引](security-fix-log.md) · [失败、修复与复测](security-rework.md) |

安全核查可从[安全预检](security-precheck.md)查看检查范围，从[冻结版安全复验](review-04.md)查看数据库修复的历史观察，从[主干安全作业](https://github.com/WafoeX/CampusClaw-Team/actions/runs/47755541014/job/146417922919)查看凭据扫描分项和锁定依赖结果。腾讯云真实模型测试另有[隔离部署记录](../docs/releases/2026-12-06-tencent-lesson11-test.md)。

## 核验结果与评分边界

- **工程基线。** 干净检出的 `79a7696` 通过 729 项断网单元/API 测试。公共授权、资料切片、限流三个模块的语句覆盖率分别为 100%、98.02%、100%，门槛逐模块设为 90%。主干 CI 的教学压测在 10 并发、120 个列表 API 样本下得到零错误、P95 115.09 ms、成功吞吐 186.61 次/秒。可从[主干工程作业](https://github.com/WafoeX/CampusClaw-Team/actions/runs/47755541014/job/146417922521)核对。
- **风险与评审。** 三查记录保留冻结版 `6503c13` 的实际观察，提交稿给出在测试服务器复跑的命令。上表第 3 项的三份记录均有仓库中的定向用例。独立 AI 复验的历史摘要另存于 review-04，其原始辅助脚本只在当时的验收机留存。[并发断言](https://github.com/WafoeX/CampusClaw-Team/blob/6503c138d4c28fb5bc522129bbc2fe189c0d89f0/tests/integration/teaching_runtime.py#L1075-L1147) · [同伴实际评审](https://github.com/WafoeX/CampusClaw-Team/pull/94)
- **提交与现场。** 未交录屏时，第 5 项按课件为 0/20，其余四项即使全满，合计上限也为 80/100。请小组在汇报当天把三分钟以内的录屏分享填到报告开头、向课堂派上传同一份报告，并在五分钟汇报中讲到第 6 节返工。评分由老师核定。[老师的提交与评分说明](https://devops.hello1023.com/课件/第11课-课件-展示与复盘/index.html)
