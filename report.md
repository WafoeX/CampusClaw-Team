# CampusClaw｜第 11 课项目报告

**仓库**　[WafoeX/CampusClaw-Team](https://github.com/WafoeX/CampusClaw-Team)　　**演示录屏下载**　尚无网盘分享链接，录屏待提交。

**小组分工**　WafoeX 负责接口安全加固与双门禁取证（提交 `a6866dc`、`61cff65`）；ricemin0216 负责候选冻结和个人电脑独立复验；lezhonglezhong 审阅最终验收 1.3，并在 Windows 11 / Chrome 完成骨架启动与测试。[冻结清单](reports/candidate-checklist.md) · [独立复验](reports/review-01.md) · [最终验收记录](reports/final-acceptance-readiness.md) · [三人实测](docs/lesson-07/acceptance.md)

## 1　项目给谁解决什么问题

CampusClaw 帮学生从本班讲义找到有出处的答案，帮教师用同一套资料组织测验、审核题目并查看本班提交结果。[师生操作指南](docs/user-guide.md)

## 2　AI 写了什么，我们怎样检查

项目代码与 OpenSpec 规约由 AI 生成。代码与规约之外，AI 编写了协作约束和七类核查清单、接口反例和场景映射、压测脚本和结果分析、评审与返工记录、门禁命令编排、启动说明和师生手册。我们用 Codex 读取仓库规则做初审，用 pytest、隔离 Compose 和 GitHub Actions 验证可观测结果，教学语义及风险取舍交成员确认。[AGENTS.md](AGENTS.md) · [apitest/cases](apitest/cases/) · [tests/scenario-map.json](tests/scenario-map.json) · [tests/bench/teaching_bench.py](tests/bench/teaching_bench.py) · [Makefile](Makefile) · [CI 工作流](.github/workflows/skeleton-check.yml) · [README.md](README.md)

| 七类核查 | 我们问什么、怎样判定 |
| --- | --- |
| 接口入口 | 匿名和跨班请求怎样响应？接口用例比对未登录 401、跨班与不存在同形 404。 |
| 业务逻辑 | 学生重复交卷会产生第二份成绩吗？对照规约重发请求，核对原任务及数据库行数。 |
| 数据库 | 分页索引可回退吗？降级再升级，比较列表、提交标识及成绩。 |
| 公共函数 | 校验逻辑能处理空值和非法类型吗？断网单元/API 用例测量授权、切片、限流三个公共模块，逐模块最低 90%，本次分别为 100%、98.02%、100%。 |
| 错误处理 | 无效口令会被误报成服务故障吗？接口回归断言 HTTP 401 与业务码 1101。 |
| 安全 | 候选制品含秘密或高危依赖吗？扫描历史、运行资产和锁定依赖；两份候选镜像全等级复扫均为 0，zlib 已升至 1.4-r0。 |
| 性能 | 十人并发读测验是否退化？固定两班各 1000 条测验，列表 API 的 120 次查询须零错误、P95 ≤ 300 ms、成功吞吐 ≥ 40 次/秒；实测 57.70 ms、265.29 次/秒、零错误。[reports/bench.md](reports/bench.md) |

## 3　审核记录：三个可复核的发现

| 手段与对象 | 判据、首次结果与复验 |
| --- | --- |
| AI 自审队列采样，脚本构造空队列 | 采样成功且队列为空应显示 0。首版丢弃样本，显示“暂无”；修正缺失状态分组的处理后，实际 MySQL 积压 0 进入面板。[reports/review-02.md](reports/review-02.md) |
| 脚本检查告警登录 | 非 ASCII 无效口令应返回 401/1101，首轮得到 503/1500。修正恒时比较的输入处理后，41 项相关回归通过。[reports/review-03.md](reports/review-03.md) |
| 独立 AI 验收员冷启动冻结制品并核对真实 SQL | 更新讲义必须同时限定班级、讲义和修订。合成教师更新后修订从 1 变为 2，MySQL 语句摘要含全部三个条件。[reports/review-04.md](reports/review-04.md) |

## 4　高风险三查：交卷、恢复与跨班访问

| 风险 | 手段、判据和实测结果 |
| --- | --- |
| 并发交卷 | 在冻结版 `6503c13` 同时提交八名学生的答卷，检查双 worker 的任务和成绩。八次请求均获 202，库内恰有八份提交、八份结果；同人同键重发取得原任务。[reports/risk-concurrency.md](reports/risk-concurrency.md) |
| 事务恢复 | 在真实 Kafka 与 MySQL 间重放已提交的事件，检查任务、发件和结果能否保持一致。两次投递只生效一批；正常路径发件一条、结果一条、孤儿任务零条。[reports/risk-transaction.md](reports/risk-transaction.md) |
| 资源权限 | 用两班身份对照同一资料与关键词。跨班资料与不存在均返回 404/1300；A 班专属词在 A 班命中一条，在 B 班为零。[reports/risk-authz.md](reports/risk-authz.md) |

在已配置 Docker 和 uv 的仓库根目录复跑三项检查：

```sh
uv run --locked python scripts/check_pytest.py -q -s tests/integration/test_compose.py -k 'real_kafka or transactions_without_broker or security_precheck'
```

## 5　门禁与演示

PR #42 刻意把存活探针的预期从 200 改成 201。实际返回 200，本地和 CI 的 `make check` 均退出 2，受保护的 main 显示合入被阻止。恢复断言后，两条流水线转绿，经评审合入。此后安全检查也列为 main 必需项。候选 `72c781f` 两道门禁通过，728 项单元/API、4 项启动、1 项教学压测及 19 项集成/浏览器回归通过。[本轮 CI](https://github.com/WafoeX/CampusClaw-Team/actions/runs/47605823582) 腾讯云公网冻结版 `827a6ff` 曾通过 19 请求烟测，异步出题却在模型调用时中断。12 月 6 日在腾讯云隔离部署 CI 构建的 `72c781f` 镜像复验，教师请求获 202，任务从 pending 经 running 到 succeeded，真实模型生成一份候选题。[腾讯云复验](docs/releases/2026-12-06-tencent-lesson11-test.md)[reports/gate-red-green.md](reports/gate-red-green.md) · [reports/candidate-checklist.md](reports/candidate-checklist.md)

PR #93 合入后，主干记录的第 10 课任务为 14/14，项目最终验收任务为 21/21。小组已确认本轮实操及五类课程差异。此前单独验证的版本 `5977446` 的 102 组问答评测中，三种检索模式各有 24/24 题依据充分、10/10 题正确拒答；教学引导另测时，一道题的关键词首问仍缺依据。[真实模型评测](docs/eval/2026-12-03-retrieval-acceptance-v2.md) · [教学引导复测](docs/eval/2026-12-03-bounded-skills-v9.md) · [真实试用](reports/feedback.md)

**录屏（待小组完成，3 分钟内）**　开头介绍师生场景，依次展示第 4 节命令和 `make check` 的实际运行与退出结果，长等待快进。再用合成账号展示教师发布已审核测验、学生保存草稿并交卷、教师查看本班成绩。课堂五分钟按本报告六节讲解，门禁投屏展示 PR 红绿记录。[师生操作指南](docs/user-guide.md) · [reports/manual-acceptance.md](reports/manual-acceptance.md)

**真人评审**　ricemin0216 要求 SQL 为 5 ms、列表 API 为 350 ms 时仍须拒绝。已补[回归用例](tests/unit/test_teaching_bench_gate.py)，待同伴复核批准；由负责人决定公网切换并签署。[原评审意见](https://github.com/WafoeX/CampusClaw-Team/pull/94#pullrequestreview-6208582767) 汇报当天上传与仓库一致的报告、录屏链接并完成五分钟讲解。

## 6　复盘：勾选任务后，为什么整轮门禁要重跑

安全修复任务 5.2 勾选完成后，场景表里的 PSC-B02 仍指向“待验证”。14:04 完整门禁在静态阶段退出 2。团队把场景绑定到实际四步实验用例，重新跑完门禁，14:15 才得到绿灯，其中 12 项集成测试用了 462.19 秒。下次在勾选任务前先核对场景映射，让这种错配在启动集成环境前暴露。我们选这次返工，是因为能查到起止时间和重跑代价；其他返工的总工时未完整记录，无法按耗时排出第一。[reports/security-rework.md](reports/security-rework.md)
