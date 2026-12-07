# 第 11 课覆盖率和教学压测门禁

课程要求公共函数覆盖率及性能退化可以阻断合入。受保护 main 的必需检查仍为 make check 与 make check-security；在原 make check 内接入 check-coverage、check-bench。检出时最新主干 a0df257 已合入 PR #93，原复核中 18/21 是更早提交的历史状态。此候选还含此前接口与镜像安全修复。

## 判据与复核

| 核查范围 | 本轮对象及办法 |
| --- | --- |
| 接口入口、业务、数据库 | 真实 MySQL 固定两班各 1000 条，沿用教师列表、学生隐藏、跨班隔离、稳定分页以及教学压测原有零错误断言。 |
| 公共函数 | coverage.py 只在开发依赖组；断网套件按 app 源码采集，access、chunking、rate_limits 三个公共模块分别验收 90% 语句覆盖率。 |
| 错误处理 | 给定超时、吞吐略低、错误样本与缺样分别验证预算函数拒绝；覆盖率对照产生低于 90% 的报告，进程退出 2。 |
| 性能 | 新门禁固定并发 1、4、10，针对并发 10 的查询要求 P95 ≤ 300 ms 且吞吐 ≥ 40 次/秒。运行器超时和现有必需断言继续生效。 |
| 安全 | 现有独立安全作业对同一候选重新采集并扫描；测试与运行时依赖分离，无业务 API 或迁移改动。 |

首次本机断网套件 722 项通过，三个模块覆盖率分别为 100%、98.0198%、100%。独立低覆盖对照 47% 退出 2。阈值边界、延迟超限、吞吐不足、样本错误/不足的五项检查通过。按用户指令中止本机镜像压测，隔离资源已回收；后续制品构建和运行均在远端执行。

首轮 CI 的静态检查发现新增规约尚未登记场景映射，从而阻断合入。6384966 绑定五个场景，保留原有检查，增加真实低覆盖非零退出反例，本机静态回归通过。[首轮运行](https://github.com/WafoeX/CampusClaw-Team/actions/runs/47605025365)

本轮使用 OpenSpec、project-add-tests、project-review，并按服务器测试部署授权读取 project-release。规约、CI、Makefile、测试、部署运维、安全、数据及评审规范为核验输入。人工代码评审及发布签署由实际人员登记。

6384966 的安全门禁通过，教学压测首轮在启动 Kafka 前因默认镜像站 TLS 握手超时失败。将教学 Compose 的镜像解析接入已有的固定 SHA-256 缓存与原仓库回退，显式配置的镜像站继续沿用。下一轮断网回归发现依赖来源测试从旧夹具位置导入辅助函数，改从定义模块导入。本机完整断网回归复跑 728 项通过；已有场景映射和安全约束均保留。[镜像站故障](https://github.com/WafoeX/CampusClaw-Team/actions/runs/47605249104) · [夹具导入故障](https://github.com/WafoeX/CampusClaw-Team/actions/runs/47605572829)

## 交付结果

固定候选 72c781f 在 GitHub 托管的 make check 与 make check-security 同时通过。常规作业中 728 项单元/API、4 项启动、1 项教学压测、19 项集成与浏览器通过。压测耗时 175.46 秒，集成段 605.85 秒。并发 10 列表 API 样本 120，P95 57.70 ms，成功吞吐 265.29 次/秒，0 错误。[常规门禁](https://github.com/WafoeX/CampusClaw-Team/actions/runs/47605823582/job/145944059528) · [安全门禁](https://github.com/WafoeX/CampusClaw-Team/actions/runs/47605823582/job/145944059701) · [完整压测与判据](../../reports/bench.md)

PR #94 承载同伴评审；覆盖率和吞吐判据是本次采用的技术下限。真人审核时登记评审人、选定阈值的业务理由及补充的测试或规则路径。录屏、课堂提交与现场汇报由小组完成。[评审入口](https://github.com/WafoeX/CampusClaw-Team/pull/94) · [腾讯云真实模型端到端复验](../releases/2026-12-06-tencent-lesson11-test.md)


## PR #94 同伴评审补测

ricemin0216 请求验证同一并发档中 SQL P95 为 5 ms、测验列表 API P95 为 350 ms 的结果必须被拒绝。新增 `test_fast_sql_cannot_mask_slow_list_api`，列出两行各 120 个样本的结果，错误数均为零、吞吐均达标，断言现有预算检查拒绝该轮。[评审原文](https://github.com/WafoeX/CampusClaw-Team/pull/94#pullrequestreview-6208582767) · [用例入口](../../tests/unit/test_teaching_bench_gate.py)

使用 project-add-tests 和 project-review 核对并运行 `uv run --locked python scripts/check_pytest.py -q --disable-socket tests/unit/test_teaching_bench_gate.py`，6 项通过。在一次性克隆中仅将被测函数的指标选择从 query 临时替换为 query_sql，单独运行新增用例，因错误实现放行而出现 DID NOT RAISE，退出 1。正式分支沿用原判定函数。该意见的 GitHub 状态为请求修改，批准由同伴本人提交。

12 月 7 日 13:20（北京时间），ricemin0216 批准了补测。PR #94 已合入 `79a7696`，主干工程与安全作业均通过。老师可从[同伴评审记录](../../reports/review-05.md)打开原评审、补测代码和合入后的实测结果。

## 12 月 7 日按评分原文复查门禁

使用 `project-add-tests` 和 `project-review` 对照 QG-F04、L10-N06、PSC-N02、PSC-F09、SEC-05 及测试、安全、运维、数据和评审规范，检查两道门禁实际读取的数据。老师要求慢查询检测能发现全表扫描，安全检查覆盖候选的完整历史。[课程要求](https://devops.hello1023.com/课件/第11课-课件-展示与复盘/index.html) · [压测判定](../../tests/bench/test_teaching_bench.py) · [安全门禁](../../scripts/check_security.py)

| 对象 | 补测办法和实际发现 | 修正后的通过条件 |
| --- | --- | --- |
| 测验列表分页 | 给出耗时达标但全表扫描、全索引扫描、缺索引或额外排序的结果，旧门禁四次放行。 | 读取 MySQL EXPLAIN 的访问类型，要求索引点查或范围查，命中索引且无需额外排序。 |
| 并发 1、4、10 的列表 API | 让第一档缺失、重复、少一个样本或含一次错误，旧门禁四次放行。 | 三档各恰有一组 120 次列表 API 测量，错误为零。十并发另验 P95 和成功吞吐。 |
| 两道凭据扫描入口 | 在临时 Git 仓库放两行无敏感信息的标记。一行只存在于合并时加入的文件，一行只存在于另一个工作树的游离提交。两入口均漏掉前者，独立安全门禁还漏掉后者。 | 两入口都核对源仓库和扫描副本的可达提交集合，并扫描合并提交与各父提交间的差异。浅克隆须报错。 |

定向复跑命令为 `uv run --locked python scripts/check_pytest.py -q --disable-socket tests/unit/test_teaching_bench_gate.py tests/unit/test_security_gate.py`。先在旧实现上跑出 10 个失败、7 个通过，退出 1。修正两道门禁并补入浅克隆用例后为 18 个通过，退出 0。首次静态检查发现测试导入未排序，修正后 `make check-static` 通过，严格规约校验 33 项通过。`make check-coverage` 断网单元与 API 共 740 项通过。授权、切片、限流三个模块的语句覆盖率分别为 100%、98.0198%、100%。[压测反例](../../tests/unit/test_teaching_bench_gate.py) · [历史完整性反例](../../tests/unit/test_security_gate.py)

另用真实 Gitleaks 8.30.1 在临时 Git 仓库运行阳性对照。专用于夹具的规则只识别两行无效标记。用正式门禁的历史副本和 Git 参数扫描，结果同时包含仅在合并时新增的文件和另一个工作树的游离提交文件，扫描器按预期退出 1。正式候选另用默认规则扫描，历史及跟踪文件均为零命中。
