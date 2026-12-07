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

## 项目成果与成员分工

### 一份讲义怎样用于问答、测验和复习

| 使用环节 | 我们交付的功能 | 可以核对的结果 |
| --- | --- | --- |
| 学生查讲义、问问题 | 教师上传讲义并建索引，学生用关键词、向量或混合检索提问，从回答中的引用打开本班原文。资料不足时提示无法作答。 | `5977446` 在同一套 34 道合成题上复测三种模式。每种模式的 24 道可答题均有充分依据，10 道无答案题均正确拒答。[三模式逐轮评测](../docs/eval/2026-12-03-retrieval-acceptance-v2.md) |
| 教师备题、审核与发布 | 教师可手工编题，也可根据讲义异步生成候选题。教师审核题目版本，再设分值、截止和答案开放时间，发布测验。 | 小组在 `827a6ff` 走通手工建题和学生交卷。该部署的 AI 出题曾失败。随后在腾讯云隔离环境，`72c781f` 用真实课程模型从讲义生成一道待审题，任务从受理进入成功。[师生实操](manual-acceptance.md#wafoex-在-827a6ff-的师生实操) · [服务器复验](../docs/releases/2026-12-06-tencent-lesson11-test.md) |
| 学生交卷、师生核对成绩 | 学生可保存草稿，正式提交后查看后台任务。教师可查看本班提交率、成绩及改分记录。学生待答案开放后查看解析，从本人错题继续追问。 | 冻结版 `6503c13` 中，八名学生并发交卷后恰有八份提交、八份成绩。两名同班教师按同一修订改分的专项测试中，一笔成功，另一笔收到 409 冲突，原规则分保留。[并发记录](risk-concurrency.md) · [改分验证](../docs/changes/2026-11-25-teacher-score-override.md) · [错题讲解](../docs/changes/2026-11-26-add-mistake-explanation.md) |

### 三位成员各自交付了什么

以下按已合入 PR 的提交账号记录各人负责的开发交付。代码与规约按课程要求由 AI 生成，成员在设备上实际操作或作出评审判断的部分另附当次记录。

**WafoeX｜从班级讲义到可核对的回答。** 负责检索问答、流式助手和班级工具接入。教师可为讲义建索引，学生检索到的段落带资料版本和出处，可回到原文核对。会话只调用教师审批启用的 MCP 工具。代表提交实现了班内三模式检索与版本化出处。[检索实现 887b70f](https://github.com/WafoeX/CampusClaw-Team/commit/887b70fa2e9f697d301141ce611b2c3a6d0552f7) · [问答 #23](https://github.com/WafoeX/CampusClaw-Team/pull/23) · [流式助手 #24](https://github.com/WafoeX/CampusClaw-Team/pull/24) · [工具审批 #26](https://github.com/WafoeX/CampusClaw-Team/pull/26)

在 `827a6ff` 上分别以 A 班教师、A 班学生和 B 班学生实操，确认本班能问答、外班看不到讲义，教师可查工具调用记录。随后加固接口，把逐模块覆盖率和列表性能接入必需门禁，并按 ricemin0216 的意见补上“SQL 快而列表慢”的回归用例。[师生实操](manual-acceptance.md#wafoex-在-827a6ff-的师生实操) · [接口加固](https://github.com/WafoeX/CampusClaw-Team/commit/a6866dc380ac4021bc1704fb029017645420992f) · [门禁 #94](https://github.com/WafoeX/CampusClaw-Team/pull/94) · [补测提交](https://github.com/WafoeX/CampusClaw-Team/commit/96752687d2cb2bcb27e74886e47797dbaa949a88)

**ricemin0216｜从教师备题到班级成绩看板。** 负责题库、测验和首版交卷评分。题目按版本审核，发布时固定测验内容，学生可保存草稿，交卷后按规则评分。随后用 Kafka 投递 AI 出题任务，将结果存为待审候选题，接通学生错题回顾和教师看板。教师因此能在同一处查看提交与成绩。[题库与评分提交 b003ee8](https://github.com/WafoeX/CampusClaw-Team/commit/b003ee825f64a912fa3de62ebf49d613c94ea902) · [题库 #25](https://github.com/WafoeX/CampusClaw-Team/pull/25) · [出题、错题与看板 #27](https://github.com/WafoeX/CampusClaw-Team/pull/27)

建立教学压测并优化测验列表分页索引。相同负载下，单并发分页 SQL 的 P95 从 4.00 ms 降至 0.98 ms，十并发完整列表接口则从 39.06 ms 变为 46.97 ms。后续评审 #94 时明确要求单独判断接口耗时。另在 macOS Safari 访问共享站，再在个人电脑启动同一冻结版，分别核对跨班资料不可见、获准工具可调用。[压测与索引 #45](https://github.com/WafoeX/CampusClaw-Team/pull/45) · [人工评审及补充用例](review-05.md) · [两次独立复验](review-01.md#ricemin0216-的-safari-复验)

**lezhonglezhong｜从交卷受理到改分和错题复习。** 在已有评分路径上增加持久交卷任务和后台评分进程。页面收到 202 后可继续查询，刷新可恢复进度，同一请求重试只产生一份成绩。随后将交卷的受理、重试和终态关联到同一任务 ID，教师可在本班审计页面追查。[持久交卷提交 255e0c4](https://github.com/WafoeX/CampusClaw-Team/commit/255e0c460bb9d876d1c01590d40e3f3f54868158) · [交卷 #78](https://github.com/WafoeX/CampusClaw-Team/pull/78) · [交卷审计 #79](https://github.com/WafoeX/CampusClaw-Team/pull/79)

交付教师改分和个人错题讲解。改分后保留规则分和历次修改，学生可见成绩与教师统计采用同一最终分。答案开放后，学生可从自己答错的题目创建专属讲解会话并追问。另在 Windows 11 的 Chrome 上启动并测试骨架，审阅冻结候选 `6503c13` 的最终验收 1.3，负责人记录的结论为“接受”。[改分 #76](https://github.com/WafoeX/CampusClaw-Team/pull/76) · [错题讲解 #77](https://github.com/WafoeX/CampusClaw-Team/pull/77) · [成员设备实测](../docs/lesson-07/acceptance.md#2026-12-05-成员启动与交叉评审汇总) · [1.3 审阅记录](manual-acceptance.md#最终验收-13-项目级独立复核)

## 核验结果与评分边界

- **工程基线。** 干净检出的 `79a7696` 通过 729 项断网单元/API 测试。公共授权、资料切片、限流三个模块的语句覆盖率分别为 100%、98.02%、100%，门槛逐模块设为 90%。主干 CI 的教学压测在 10 并发、120 个列表 API 样本下得到零错误、P95 115.09 ms、成功吞吐 186.61 次/秒。可从[主干工程作业](https://github.com/WafoeX/CampusClaw-Team/actions/runs/47755541014/job/146417922521)核对。
- **风险与评审。** 三查记录保留冻结版 `6503c13` 的实际观察，提交稿给出在测试服务器复跑的命令。上表第 3 项的三份记录均有仓库中的定向用例。独立 AI 复验的历史摘要另存于 review-04，其原始辅助脚本只在当时的验收机留存。[并发断言](https://github.com/WafoeX/CampusClaw-Team/blob/6503c138d4c28fb5bc522129bbc2fe189c0d89f0/tests/integration/teaching_runtime.py#L1075-L1147) · [同伴实际评审](https://github.com/WafoeX/CampusClaw-Team/pull/94)
- **提交与现场。** 未交录屏时，第 5 项按课件为 0/20，其余四项即使全满，合计上限也为 80/100。请小组在汇报当天把三分钟以内的录屏分享填到报告开头、向课堂派上传同一份报告，并在五分钟汇报中讲到第 6 节返工。评分由老师核定。[老师的提交与评分说明](https://devops.hello1023.com/课件/第11课-课件-展示与复盘/index.html)
