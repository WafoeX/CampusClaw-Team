# 项目报告 · CampusClaw · Freebird 小组

- **项目**　CampusClaw 班级智能助学系统
- **成员与分工**
  - **WafoeX（讲义问答与工具接入）**　用本班师生和外班学生账号核对讲义引用、跨班隔离和获批工具的调用结果。[问答 #23][ask-pr]、[工具 #26][mcp-pr]
  - **ricemin0216（出题、测验与首版评分）**　负责题库审核、测验发布与成绩看板，在评审时确认以教师打开测验列表的完整接口耗时判定性能。[题库 #25][quiz-pr]、[看板 #27][jobs-pr]、[评审 #94][decision]
  - **lezhonglezhong（交卷恢复、改分与错题讲解）**　负责交卷任务持久化及改分留痕，审阅冻结版本的权限和事务验收记录。[交卷 #78][submit-pr]、[改分 #76][score-pr]、[错题 #77][mistake-pr]
- **仓库地址**　[github.com/WafoeX/CampusClaw-Team][repo]
- **演示视频下载地址**　<https://disk.pku.edu.cn/link/AA5EBBC9FEA5F64632BD40F0A546E6E8EE>\
  北大网盘文件夹 **Freebird**　　提取码 **N4AA**　　有效期至 **2027-01-07 10:32**
- **使用的 Harness**　Codex　　**支撑记录目录**　[`reports/`][records-dir]　　**报告日期**　2026-12-07

## 1　一句话介绍

在 CampusClaw 中，学生可围绕[本班讲义][guide]向 AI 提问、点开引用核对原文，并在答案开放后追问错题解法，教师则可用同一份讲义生成候选题，审核后发布测验，再根据逐题正确率确定讲评重点。

## 2　AI 写了什么

全部代码、规约与文档均由 AI 生成，组员负责审查和验收。Codex 按 [`AGENTS.md`][rules] 中的“Harness 七类核查”逐项自审，脚本验证结果，有歧义的业务要求经人工确认后补充相应的回归用例。

- **规则与操作说明**　[`docs/standards/`][standards] 规定变更完成条件，[`.agents/skills/project-review/SKILL.md`][review-skill] 规定如何记录评审证据。
- **测试用例**　[`apitest/cases/`][cases] 包含参数与权限反例，[`tests/scenario-map.json`][scenarios] 将规约场景对应到测试断言。
- **评审与风险记录**　AI 起草第 3 节的四份审核记录和第 4 节的三份风险记录，逐份写明检查手段、判据及结果。
- **压测与门禁**　[`tests/bench/teaching_bench.py`][bench-script] 测量分页 SQL 和列表接口耗时，数据见 [`reports/bench.md`][bench]。[`Makefile`][make] 编排检查，[`.github/workflows/skeleton-check.yml`][ci] 在合并前执行。
- **使用文档**　[`README.md`][readme] 说明环境配置和启动步骤，[`docs/user-guide.md`][guide] 说明师生如何问答、交卷和查看反馈。

| 类 | 核查问题 | 检查手段 |
| --- | --- | --- |
| 接口入口 | 请求被拒时，状态码对吗？ | <kbd style="color:#982734;border:1px solid #ba626a;border-radius:4px;background:#fff5f5;padding:0 4px;white-space:nowrap"><b>AI 自审</b></kbd> 核对路由与参数。<kbd style="color:#982734;border:1px solid #ba626a;border-radius:4px;background:#fff5f5;padding:0 4px;white-space:nowrap"><b>脚本</b></kbd> 断言非法参数返回 400、未登录返回 401、跨班读取返回 404。 |
| 业务逻辑 | 重复交卷会多算一次吗？ | <kbd style="color:#982734;border:1px solid #ba626a;border-radius:4px;background:#fff5f5;padding:0 4px;white-space:nowrap"><b>AI 自审</b></kbd> 对照交卷状态。<kbd style="color:#982734;border:1px solid #ba626a;border-radius:4px;background:#fff5f5;padding:0 4px;white-space:nowrap"><b>脚本</b></kbd> 重发请求，核对任务编号与成绩条数。<kbd style="color:#982734;border:1px solid #ba626a;border-radius:4px;background:#fff5f5;padding:0 4px;white-space:nowrap"><b>人工确认</b></kbd> 明确有歧义的计分规则及其验收判据。 |
| 数据库 | 评分写入失败会留下部分数据吗？ | <kbd style="color:#982734;border:1px solid #ba626a;border-radius:4px;background:#fff5f5;padding:0 4px;white-space:nowrap"><b>AI 自审</b></kbd> 检查事务边界。<kbd style="color:#982734;border:1px solid #ba626a;border-radius:4px;background:#fff5f5;padding:0 4px;white-space:nowrap"><b>脚本</b></kbd> 注入 MySQL 写入故障，断言正式提交为 0、看板均分为空。 |
| 公共函数 | 空白和超长输入如何处理？ | <kbd style="color:#982734;border:1px solid #ba626a;border-radius:4px;background:#fff5f5;padding:0 4px;white-space:nowrap"><b>AI 自审</b></kbd> 核对输入约定。<kbd style="color:#982734;border:1px solid #ba626a;border-radius:4px;background:#fff5f5;padding:0 4px;white-space:nowrap"><b>脚本</b></kbd> 测试空白与超长输入，授权、切片、限流三模块覆盖率各须 ≥ 90%。 |
| 错误处理 | 出题任务写入失败时如何响应？ | <kbd style="color:#982734;border:1px solid #ba626a;border-radius:4px;background:#fff5f5;padding:0 4px;white-space:nowrap"><b>AI 自审</b></kbd> 核对错误码。<kbd style="color:#982734;border:1px solid #ba626a;border-radius:4px;background:#fff5f5;padding:0 4px;white-space:nowrap"><b>脚本</b></kbd> 模拟发件记录写入失败，断言返回 503/1500，任务与审计均无新增。 |
| 安全 | 班级资料或凭据会泄露吗？ | <kbd style="color:#982734;border:1px solid #ba626a;border-radius:4px;background:#fff5f5;padding:0 4px;white-space:nowrap"><b>AI 自审</b></kbd> 核对班级权限与凭据范围。<kbd style="color:#982734;border:1px solid #ba626a;border-radius:4px;background:#fff5f5;padding:0 4px;white-space:nowrap"><b>脚本</b></kbd> 用两班账号互查资源，扫描 Git 历史、工作区、页面、日志及两类镜像。 |
| 性能 | 教师打开测验列表要等多久？ | <kbd style="color:#982734;border:1px solid #ba626a;border-radius:4px;background:#fff5f5;padding:0 4px;white-space:nowrap"><b>AI 自审</b></kbd> 分析耗时环节。<kbd style="color:#982734;border:1px solid #ba626a;border-radius:4px;background:#fff5f5;padding:0 4px;white-space:nowrap"><b>人工确认</b></kbd> 按完整列表接口验收。<kbd style="color:#982734;border:1px solid #ba626a;border-radius:4px;background:#fff5f5;padding:0 4px;white-space:nowrap"><b>脚本</b></kbd> 以 10 并发压测，要求 P95 ≤ 300 ms、吞吐 ≥ 40 次/秒，实测 102.45 ms、235.84 次/秒。 |

## 3　审核记录

| # | 用什么手段查 | 查了什么 | 怎么判的 | 结果 |
| --- | --- | --- | --- | --- |
| 1 | <kbd style="color:#982734;border:1px solid #ba626a;border-radius:4px;background:#fff5f5;padding:0 4px;white-space:nowrap"><b>AI 自审</b></kbd> 核对采样逻辑。<kbd style="color:#982734;border:1px solid #ba626a;border-radius:4px;background:#fff5f5;padding:0 4px;white-space:nowrap"><b>脚本</b></kbd> 构造空队列。 | 告警面板如何显示待办数 | 有采样且无待办应显示 0，未采样才显示“暂无”。 | 首轮误报“暂无”。将有效样本中缺失的待办分组按 0 计，面板实测显示 0，41 项相关回归通过。[`reports/review-02.md`][review02] |
| 2 | <kbd style="color:#982734;border:1px solid #ba626a;border-radius:4px;background:#fff5f5;padding:0 4px;white-space:nowrap"><b>脚本</b></kbd> 提交异常口令。 | 告警登录收到含非 ASCII 字符的无效口令 | 应返回 HTTP 401、业务码 1101，表示认证失败。 | 首轮误报服务故障（503/1500）。修正口令校验与比较后，该反例返回 401/1101，另有 2 项 TLS／浏览器测试通过。[`reports/review-03.md`][review03] |
| 3 | <kbd style="color:#982734;border:1px solid #ba626a;border-radius:4px;background:#fff5f5;padding:0 4px;white-space:nowrap"><b>脚本</b></kbd> 独立 AI 验收员运行用例，核对 MySQL 更新语句。 | 教师修改本班讲义标题 | 更新须同时匹配班级、讲义编号和当前修订号。 | 早期部分更新只按讲义编号定位。复测时，更新语句包含上述三个条件，标题修改成功，修订号从 1 增至 2。[`reports/review-04.md`][review04] |
| 4 | <kbd style="color:#982734;border:1px solid #ba626a;border-radius:4px;background:#fff5f5;padding:0 4px;white-space:nowrap"><b>人工确认</b></kbd> 在 [PR #94][decision] 中确定接口耗时的验收判据。<kbd style="color:#982734;border:1px solid #ba626a;border-radius:4px;background:#fff5f5;padding:0 4px;white-space:nowrap"><b>脚本</b></kbd> 验证拦截结果。 | 教师打开测验列表时，按哪段耗时验收 | 10 并发时，完整列表接口的 P95 超过 300 ms 就应阻止合入。 | 按评审意见补充[回归用例][budget-test]，模拟 SQL 与接口的 P95 分别为 5 ms 和 350 ms。误选 SQL 时用例失败，改用接口指标后 6 项单测通过，评审人批准。[`reports/review-05.md`][review05] |

## 4　高风险三查

- **并发** <kbd style="color:#982734;border:1px solid #ba626a;border-radius:4px;background:#fff5f5;padding:0 4px;white-space:nowrap"><b>脚本</b></kbd>　8 名学生同时交卷，由两个后台进程评分，每人应只计一次。实测恰有 8 份提交、8 份成绩，同一学生用相同幂等键重试取回原任务。[`reports/risk-concurrency.md`][risk-concurrency]
- **事务** <kbd style="color:#982734;border:1px solid #ba626a;border-radius:4px;background:#fff5f5;padding:0 4px;white-space:nowrap"><b>脚本</b></kbd>　注入评分写入故障，检查事务是否完整回滚。实测正式提交为 0、看板均分为空。另将同一出题事件投递两次，库中仅有 1 道待审题和 1 条任务结果。[`reports/risk-transaction.md`][risk-transaction]
- **权限** <kbd style="color:#982734;border:1px solid #ba626a;border-radius:4px;background:#fff5f5;padding:0 4px;white-space:nowrap"><b>脚本</b></kbd>　两个班分别读取讲义、检索同一专属词。实测本班命中并能核对出处，跨班直接读取与资源不存在同为 404/1300，跨班检索返回空集且无引文。[`reports/risk-authz.md`][risk-authz]

三项结果来自版本 `6503c13`。按 [`README.md`][readme] 配好测试服务器后，可在仓库根目录复跑：

```sh
uv run --locked python scripts/check_pytest.py -q tests/integration/test_compose.py \
  -k 'cold_start_and_recovery or real_kafka_and_candidate_recovery or security_precheck'
```

## 5　门禁与演示

- **一次真实拦截**　[PR #42][gate-pr] 将 `/live` 的测试预期从 200 改为 201，实际仍返回 200。`make check` 退出 2，主干阻止合并。恢复断言后 CI 转绿，经评审合入。[`reports/gate-red-green.md`][red-green]
- **验证命令**　按根目录 [`README.md`][readme] 配好测试服务器后依次执行。在提交 [`47d620e`][candidate-ci] 上，两道门禁均退出 0，740 项单元／接口测试、4 项启动测试、1 项压测、19 项集成／浏览器测试通过，高危及严重依赖漏洞均为 0。

```sh
make check &&
assets="$(mktemp -d reports/lesson11.XXXXXX)/assets" &&
CAMPUSCLAW_SECURITY_ASSETS="$assets" uv run --locked python scripts/check_pytest.py \
  -q tests/integration/test_compose.py -k security_precheck &&
make check-security SECURITY_ASSETS="$assets"
```

- **演示录屏**　3 分钟内先介绍项目，依次展示上述命令及结果，再登录教师账号上传讲义，切换学生账号提问并打开引用原文。

## 6　复盘

场景映射漏改是安全归档中代价最大的两次返工之一。任务 5.2 已勾选，[`tests/scenario-map.json`][scenarios] 中的 PSC-B02 仍标为“待验证”。14:04 门禁失败，改为关联已执行的四步实验后，14:15 复测通过。前后约 11 分钟，其中重跑 12 项集成测试耗时 462.19 秒。此后应先核对场景对应的断言，再勾选任务。[`reports/security-rework.md`][rework]

[ask-pr]: https://github.com/WafoeX/CampusClaw-Team/pull/23
[mcp-pr]: https://github.com/WafoeX/CampusClaw-Team/pull/26
[quiz-pr]: https://github.com/WafoeX/CampusClaw-Team/pull/25
[jobs-pr]: https://github.com/WafoeX/CampusClaw-Team/pull/27
[decision]: https://github.com/WafoeX/CampusClaw-Team/pull/94#pullrequestreview-6208582767
[submit-pr]: https://github.com/WafoeX/CampusClaw-Team/pull/78
[score-pr]: https://github.com/WafoeX/CampusClaw-Team/pull/76
[mistake-pr]: https://github.com/WafoeX/CampusClaw-Team/pull/77
[repo]: https://github.com/WafoeX/CampusClaw-Team
[records-dir]: https://github.com/WafoeX/CampusClaw-Team/tree/c16283a6fef090d13ce89e8079ed0c85c4d4d4c9/reports
[guide]: https://github.com/WafoeX/CampusClaw-Team/blob/79a76967b44dae04d201be93d454a0131a6dcdce/docs/user-guide.md
[rules]: https://github.com/WafoeX/CampusClaw-Team/blob/79a76967b44dae04d201be93d454a0131a6dcdce/AGENTS.md
[standards]: https://github.com/WafoeX/CampusClaw-Team/tree/79a76967b44dae04d201be93d454a0131a6dcdce/docs/standards
[review-skill]: https://github.com/WafoeX/CampusClaw-Team/blob/79a76967b44dae04d201be93d454a0131a6dcdce/.agents/skills/project-review/SKILL.md
[cases]: https://github.com/WafoeX/CampusClaw-Team/tree/79a76967b44dae04d201be93d454a0131a6dcdce/apitest/cases
[scenarios]: https://github.com/WafoeX/CampusClaw-Team/blob/79a76967b44dae04d201be93d454a0131a6dcdce/tests/scenario-map.json
[bench-script]: https://github.com/WafoeX/CampusClaw-Team/blob/47d620e5596f366fb21291ef5540f74333d08dad/tests/bench/teaching_bench.py
[bench]: https://github.com/WafoeX/CampusClaw-Team/blob/c16283a6fef090d13ce89e8079ed0c85c4d4d4c9/reports/bench.md#候选-47d620e-的服务器复验
[make]: https://github.com/WafoeX/CampusClaw-Team/blob/79a76967b44dae04d201be93d454a0131a6dcdce/Makefile
[ci]: https://github.com/WafoeX/CampusClaw-Team/blob/79a76967b44dae04d201be93d454a0131a6dcdce/.github/workflows/skeleton-check.yml
[readme]: https://github.com/WafoeX/CampusClaw-Team/blob/79a76967b44dae04d201be93d454a0131a6dcdce/README.md
[review02]: https://github.com/WafoeX/CampusClaw-Team/blob/929178ed91138dfd7124fa9f1c9988056d571320/reports/review-02.md
[review03]: https://github.com/WafoeX/CampusClaw-Team/blob/929178ed91138dfd7124fa9f1c9988056d571320/reports/review-03.md
[review04]: https://github.com/WafoeX/CampusClaw-Team/blob/79a76967b44dae04d201be93d454a0131a6dcdce/reports/review-04.md
[budget-test]: https://github.com/WafoeX/CampusClaw-Team/blob/79a76967b44dae04d201be93d454a0131a6dcdce/tests/unit/test_teaching_bench_gate.py#L19-L25
[review05]: https://github.com/WafoeX/CampusClaw-Team/blob/929178ed91138dfd7124fa9f1c9988056d571320/reports/review-05.md
[risk-concurrency]: https://github.com/WafoeX/CampusClaw-Team/blob/79a76967b44dae04d201be93d454a0131a6dcdce/reports/risk-concurrency.md
[risk-transaction]: https://github.com/WafoeX/CampusClaw-Team/blob/79a76967b44dae04d201be93d454a0131a6dcdce/reports/risk-transaction.md
[risk-authz]: https://github.com/WafoeX/CampusClaw-Team/blob/79a76967b44dae04d201be93d454a0131a6dcdce/reports/risk-authz.md
[gate-pr]: https://github.com/WafoeX/CampusClaw-Team/pull/42
[red-green]: https://github.com/WafoeX/CampusClaw-Team/blob/79a76967b44dae04d201be93d454a0131a6dcdce/reports/gate-red-green.md
[candidate-ci]: https://github.com/WafoeX/CampusClaw-Team/actions/runs/47795211120
[rework]: https://github.com/WafoeX/CampusClaw-Team/blob/79a76967b44dae04d201be93d454a0131a6dcdce/reports/security-rework.md
