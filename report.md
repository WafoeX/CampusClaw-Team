# CampusClaw 班级智能助学系统｜第 11 课项目报告

**Freebird 小组** · 2026-12-07 · [github.com/WafoeX/CampusClaw-Team][repo] · [工程基线 79a7696][revision] · [成果与分工明细][records] · [详细核查报告][audit]

| 演示录屏下载地址（百度网盘或北大网盘） | 提取码（如需） |
| --- | --- |
|  |  |

**小组完成的工作与分工**

- **WafoeX｜讲义问答与工具接入。** 把讲义索引、班内检索和原文引用接到师生页面，让助手能调用教师批准的 MCP 工具。加固接口，并将公共函数覆盖率和测验列表压测设为合入条件。[问答 #23][ask-pr] · [工具 #26][mcp-pr] · [门禁 #94][pr94]
- **ricemin0216｜出题、测验与性能验证。** 实现题目审核、测验发布、草稿和自动评分，再接入后台 AI 出题与教师学习看板。为测验列表建立压测基线、增加分页索引，并在个人电脑复验跨班隔离和工具调用。[题库 #25][quiz-pr] · [出题与看板 #27][jobs-pr] · [压测 #45][bench-pr]
- **lezhonglezhong｜交卷、改分与错题讲解。** 把交卷改为可恢复的后台任务，重试只计一次。教师改分后仍能查到原分和修改历史，学生可在答案开放后发起错题讲解。用 Windows 11 的 Chrome 验证骨架，并审阅冻结版的权限和事务验收。[交卷 #78][submit-pr] · [改分 #76][score-pr] · [错题 #77][mistake-pr]

## 1　项目给谁解决什么问题

CampusClaw 让学生提问时能点回本班讲义核对依据、交卷后能按错题复习，也让教师从同一份讲义备题、发布测验并查看提交率和成绩，省去逐份汇总的工作。[师生使用指南][guide]

## 2　AI 写了什么，怎样核查

代码和 OpenSpec 规约由 AI 生成。AI 还编写了七类规则、接口反例与场景表、压测与分析、门禁编排、师生手册，以及下文的评审、三查和返工记录。Codex 按规则自审，pytest 复验，GitHub Actions 执行门禁。[AGENTS.md][rules] · [apitest/cases/][cases] · [tests/scenario-map.json][scenarios] · [tests/bench/teaching_bench.py][bench-script] · [reports/bench.md][bench] · [Makefile][make] · [.github/workflows/skeleton-check.yml][ci] · [docs/user-guide.md][guide]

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

按仓库说明配好测试服务器。在仓库根目录依次验证工程、并发与事务、权限和安全门禁。权限用例会采集本轮扫描的资产。[环境与启动说明][readme]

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

小组实操走通了教师上传讲义、同班学生问答、外班不可见，以及教师手工建题、学生交卷。腾讯云隔离测试另用真实模型从讲义生成了一道待审题。[师生实操][manual] · [真实模型复验][tencent]

## 6　返工复盘

安全修复归档列出了代价最大的两次返工，我们选取有完整重跑时间的一次。勾选任务 5.2 后，场景 PSC-B02 仍指向“待验证”，14:04 静态门禁退出 2。把场景绑定到真实的四步实验用例后，整轮门禁到 14:15 才转绿，单是重跑 12 项集成测试就用了 462.19 秒。下次勾选任务前先运行场景映射检查，让这类错配在启动集成环境前暴露。[reports/security-fix-log.md][rework-index] · [reports/security-rework.md][rework]

[repo]: https://github.com/WafoeX/CampusClaw-Team
[revision]: https://github.com/WafoeX/CampusClaw-Team/commit/79a76967b44dae04d201be93d454a0131a6dcdce
[records]: https://github.com/WafoeX/CampusClaw-Team/blob/e23a2361753abdcf8591aa424f966ce51aacc7ec/reports/README.md#项目成果与成员分工
[audit]: https://github.com/WafoeX/CampusClaw-Team/blob/e23a2361753abdcf8591aa424f966ce51aacc7ec/docs/changes/2026-12-05-lesson-11-report.md
[ask-pr]: https://github.com/WafoeX/CampusClaw-Team/pull/23
[mcp-pr]: https://github.com/WafoeX/CampusClaw-Team/pull/26
[quiz-pr]: https://github.com/WafoeX/CampusClaw-Team/pull/25
[jobs-pr]: https://github.com/WafoeX/CampusClaw-Team/pull/27
[bench-pr]: https://github.com/WafoeX/CampusClaw-Team/pull/45
[submit-pr]: https://github.com/WafoeX/CampusClaw-Team/pull/78
[score-pr]: https://github.com/WafoeX/CampusClaw-Team/pull/76
[mistake-pr]: https://github.com/WafoeX/CampusClaw-Team/pull/77
[pr94]: https://github.com/WafoeX/CampusClaw-Team/pull/94
[decision]: https://github.com/WafoeX/CampusClaw-Team/pull/94#pullrequestreview-6208582767
[manual]: https://github.com/WafoeX/CampusClaw-Team/blob/79a76967b44dae04d201be93d454a0131a6dcdce/reports/manual-acceptance.md#wafoex-在-827a6ff-的师生实操
[tencent]: https://github.com/WafoeX/CampusClaw-Team/blob/79a76967b44dae04d201be93d454a0131a6dcdce/docs/releases/2026-12-06-tencent-lesson11-test.md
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
