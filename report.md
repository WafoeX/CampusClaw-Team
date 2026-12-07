# CampusClaw 班级智能助学系统｜第 11 课项目报告

**Freebird 小组** · 2026-12-07 · [github.com/WafoeX/CampusClaw-Team][repo] · [工程基线 79a7696][revision] · [证据索引][records] · [详细核查报告][audit]

| 演示录屏下载地址（百度网盘或北大网盘） | 提取码（如需） |
| --- | --- |
|  |  |

**成员分工**

- WafoeX 加固接口并验证工程与安全门禁。[实现 a6866dc][security-fix] · [验证 61cff65][security-proof]
- ricemin0216 在个人电脑复验冻结版，审阅列表性能门槛。[reports/review-01.md][review01] · [PR #94][pr94]
- lezhonglezhong 审阅项目最终验收 1.3，并在 Windows 11 的 Chrome 上完成骨架启动与测试。[reports/manual-acceptance.md][manual] · [docs/lesson-07/acceptance.md][team]

## 1　项目给谁解决什么问题

CampusClaw 让学生答疑时能从引用回到本班讲义原文，也让教师发布测验后直接看到谁已交卷、成绩如何，省去逐份汇总的工作。[docs/user-guide.md][guide]

## 2　AI 写了什么，怎样核查

代码与 OpenSpec 规约由 AI 生成。AI 还编写了七类规则（[AGENTS.md][rules]）、接口反例与场景索引（[apitest/cases/][cases]、[tests/scenario-map.json][scenarios]）、压测脚本与分析（[tests/bench/teaching_bench.py][bench-script]、[reports/bench.md][bench]）、门禁编排（[Makefile][make]、[.github/workflows/skeleton-check.yml][ci]）、启动与师生手册（[README.md][readme]、[docs/user-guide.md][guide]），以及下文的评审、三查与返工记录。Codex 按规则自审，pytest 在隔离 Compose 环境复验，GitHub Actions 执行门禁。

| 核查问题 | 检查手段、判据或实测 |
| --- | --- |
| 接口入口 · 请求被拒时返回什么？ | 接口用例断言非法参数 400、未登录 401、跨班与不存在同形 404。 |
| 业务逻辑 · 重交会重复计分吗？ | 对照规约并发重发同一请求，核对任务标识与成绩行数。 |
| 数据库 · 回退索引会改动成绩吗？ | 迁移降级再升级，对比索引、列表、提交标识及成绩。 |
| 公共函数 · 空白与超长输入怎样处理？ | 单测断言切片拒绝这两类输入。语句覆盖率逐模块设限 90%，授权、切片、限流实测 100%、98.02%、100%。 |
| 错误处理 · 出题任务写入失败会报成功吗？ | 注入发件记录写入故障，核验返回 503/1500，任务与审计均无新增。 |
| 安全 · 代码或制品含凭据、高危依赖吗？ | Gitleaks、Trivy 扫描历史、工作区、前端、日志及两份镜像，凭据命中均为 0。锁定依赖高危、严重漏洞均为 0。[安全作业][security-job] |
| 性能 · 十人并发读测验列表要等多久？ | 每班 1,000 条，10 并发读 120 次。要求零错误、P95 ≤ 300 ms、成功吞吐 ≥ 40 次/秒。实测零错误、115.09 ms、186.61 次/秒。[压测日志][gate-job] |

## 3　审核记录

- **队列采样（AI 自审与脚本）。** 已采样的空队列应显示 0。首版丢弃空分组样本，误报“暂无”。修复后，隔离 MySQL 的实际积压 0 出现在面板上。[reports/review-02.md][review02]
- **告警登录（脚本）。** 非 ASCII 无效口令应返回 401/1101，实得 503/1500。修正口令比较后，含该反例的 41 项回归通过。[reports/review-03.md][review03]
- **列表延迟（同伴评审）。** ricemin0216 要求即使分页 SQL 只耗时 5 ms，列表 API 达到 350 ms 也必须拦截。小组补上这一用例，故意误选 SQL 时断言失败，改回后通过。原评审人于 12 月 7 日批准。[reports/review-05.md][review05] · [评审原文][decision] · [新增用例][budget-test]

## 4　并发、事务与权限

以下为冻结版本 `6503c13` 的脚本实测，第 5 节给出主干的定向复跑命令。

- **并发交卷。** 八名学生同时交卷，每人只应计分一次。遇到 503 最多重试两次，八人最终均获 202。两个线程各运行一个 worker，库中恰有八份提交、八份成绩。同人同键重发取回原任务。[reports/risk-concurrency.md][risk-concurrency]
- **事务恢复。** 在真实 Kafka 和 MySQL 间重放出题事件，要求重复投递只生效一次。两个消费位置读到同一事件，库中仅有一道待审题和一条任务结果。[reports/risk-transaction.md][risk-transaction]
- **资源权限。** 用两班账号读取讲义，核对资源隔离。跨班与不存在同为 404/1300。本班关键词能查到原文，另一班查同词结果为空、没有引文。[reports/risk-authz.md][risk-authz]

## 5　门禁与演示

PR #42 将存活探针的预期从 200 改为 201。实际返回 200，CI 的 `make check` 退出 2，受保护的主干阻止合并。恢复断言后检查转绿，PR 经评审合入。12 月 7 日的主干运行中，两道必需门禁均退出 0，729 项单元/API、4 项启动、1 项教学压测和 19 项集成/浏览器测试通过。[reports/gate-red-green.md][red-green] · [红轮][red] · [绿轮][green] · [本次主干 CI][main-ci]

在测试服务器完整克隆仓库，按 [README.md][readme] 配好 Docker Compose、uv、Python 3.13、Node.js 22、OpenSpec 和 OpenSSL。在仓库根目录依次运行工程门禁、并发与事务用例、权限用例、安全门禁。权限用例会采集本次扫描所需的资产。

```sh
make check
suite=tests/integration/test_compose.py
uv run --locked python scripts/check_pytest.py -q "$suite" \
  -k 'real_kafka or transactions_without_broker'
assets="$(mktemp -d reports/lesson11.XXXXXX)/assets"
CAMPUSCLAW_SECURITY_ASSETS="$assets" uv run --locked \
  python scripts/check_pytest.py -q "$suite" -k security_precheck
make check-security SECURITY_ASSETS="$assets"
```

核心操作从教师登录、审核题目并发布测验开始。学生登录后保存草稿并交卷，教师在本班学习看板核对提交人数和成绩。[docs/user-guide.md][guide]

## 6　返工复盘

安全修复归档列出了代价最大的两次返工，我们选取有完整重跑时间的一次。勾选任务 5.2 后，场景 PSC-B02 仍指向“待验证”，14:04 静态门禁退出 2。把场景绑定到真实的四步实验用例后，整轮门禁到 14:15 才转绿，单是重跑 12 项集成测试就用了 462.19 秒。下次勾选任务前先运行场景映射检查，让这类错配在启动集成环境前暴露。[reports/security-fix-log.md][rework-index] · [reports/security-rework.md][rework]

[repo]: https://github.com/WafoeX/CampusClaw-Team
[revision]: https://github.com/WafoeX/CampusClaw-Team/commit/79a76967b44dae04d201be93d454a0131a6dcdce
[records]: https://github.com/WafoeX/CampusClaw-Team/blob/929178ed91138dfd7124fa9f1c9988056d571320/reports/README.md
[audit]: https://github.com/WafoeX/CampusClaw-Team/blob/929178ed91138dfd7124fa9f1c9988056d571320/docs/changes/2026-12-05-lesson-11-report.md
[security-fix]: https://github.com/WafoeX/CampusClaw-Team/commit/a6866dc380ac4021bc1704fb029017645420992f
[security-proof]: https://github.com/WafoeX/CampusClaw-Team/commit/61cff6573c47243b9e33e9c14db2015cbcfd9a4d
[pr94]: https://github.com/WafoeX/CampusClaw-Team/pull/94
[decision]: https://github.com/WafoeX/CampusClaw-Team/pull/94#pullrequestreview-6208582767
[review01]: https://github.com/WafoeX/CampusClaw-Team/blob/79a76967b44dae04d201be93d454a0131a6dcdce/reports/review-01.md
[manual]: https://github.com/WafoeX/CampusClaw-Team/blob/79a76967b44dae04d201be93d454a0131a6dcdce/reports/manual-acceptance.md
[team]: https://github.com/WafoeX/CampusClaw-Team/blob/79a76967b44dae04d201be93d454a0131a6dcdce/docs/lesson-07/acceptance.md
[guide]: https://github.com/WafoeX/CampusClaw-Team/blob/79a76967b44dae04d201be93d454a0131a6dcdce/docs/user-guide.md
[rules]: https://github.com/WafoeX/CampusClaw-Team/blob/79a76967b44dae04d201be93d454a0131a6dcdce/AGENTS.md
[cases]: https://github.com/WafoeX/CampusClaw-Team/tree/79a76967b44dae04d201be93d454a0131a6dcdce/apitest/cases
[scenarios]: https://github.com/WafoeX/CampusClaw-Team/blob/79a76967b44dae04d201be93d454a0131a6dcdce/tests/scenario-map.json
[bench-script]: https://github.com/WafoeX/CampusClaw-Team/blob/79a76967b44dae04d201be93d454a0131a6dcdce/tests/bench/teaching_bench.py
[bench]: https://github.com/WafoeX/CampusClaw-Team/blob/929178ed91138dfd7124fa9f1c9988056d571320/reports/bench.md
[make]: https://github.com/WafoeX/CampusClaw-Team/blob/79a76967b44dae04d201be93d454a0131a6dcdce/Makefile
[ci]: https://github.com/WafoeX/CampusClaw-Team/blob/79a76967b44dae04d201be93d454a0131a6dcdce/.github/workflows/skeleton-check.yml
[readme]: https://github.com/WafoeX/CampusClaw-Team/blob/79a76967b44dae04d201be93d454a0131a6dcdce/README.md
[gate-job]: https://github.com/WafoeX/CampusClaw-Team/actions/runs/47755541014/job/146417922521#step:7:1
[security-job]: https://github.com/WafoeX/CampusClaw-Team/actions/runs/47755541014/job/146417922919#step:5:1
[budget-test]: https://github.com/WafoeX/CampusClaw-Team/blob/79a76967b44dae04d201be93d454a0131a6dcdce/tests/unit/test_teaching_bench_gate.py#L19-L25
[review02]: https://github.com/WafoeX/CampusClaw-Team/blob/929178ed91138dfd7124fa9f1c9988056d571320/reports/review-02.md
[review03]: https://github.com/WafoeX/CampusClaw-Team/blob/929178ed91138dfd7124fa9f1c9988056d571320/reports/review-03.md
[review05]: https://github.com/WafoeX/CampusClaw-Team/blob/929178ed91138dfd7124fa9f1c9988056d571320/reports/review-05.md
[risk-concurrency]: https://github.com/WafoeX/CampusClaw-Team/blob/79a76967b44dae04d201be93d454a0131a6dcdce/reports/risk-concurrency.md
[risk-transaction]: https://github.com/WafoeX/CampusClaw-Team/blob/79a76967b44dae04d201be93d454a0131a6dcdce/reports/risk-transaction.md
[risk-authz]: https://github.com/WafoeX/CampusClaw-Team/blob/79a76967b44dae04d201be93d454a0131a6dcdce/reports/risk-authz.md
[red-green]: https://github.com/WafoeX/CampusClaw-Team/blob/79a76967b44dae04d201be93d454a0131a6dcdce/reports/gate-red-green.md
[red]: https://github.com/WafoeX/CampusClaw-Team/actions/runs/44030607570
[green]: https://github.com/WafoeX/CampusClaw-Team/actions/runs/44030820957
[main-ci]: https://github.com/WafoeX/CampusClaw-Team/actions/runs/47755541014
[rework-index]: https://github.com/WafoeX/CampusClaw-Team/blob/79a76967b44dae04d201be93d454a0131a6dcdce/reports/security-fix-log.md
[rework]: https://github.com/WafoeX/CampusClaw-Team/blob/79a76967b44dae04d201be93d454a0131a6dcdce/reports/security-rework.md
