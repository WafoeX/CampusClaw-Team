# 异步教学事务与恢复复核

2026-11-13，候选源码 `4aa4953`。与[并发复核](risk-concurrency.md)同轮实测，2 项通过。

- 注入发件写失败，候选受理返回 `503/1500`，任务无新增。注入评分结果写失败，正式交卷和结果同时回滚，恢复后只保留一份评分。
- 消费者未运行时，候选受理返回 202，任务可读为 pending，任务与发件记录均存在。Kafka 停机时人工交卷仍返回 201，保持同一评分事务。
- 目标 topic 不可用时没有成功回执。真实回执丢失后使用同一事件标识重投。消费者在数据库提交后、提交 offset 前中断，重启后读到同事件两次，数据库仅一批草稿和一条结果。
- 另一条候选经实际租约进入 running，旧执行者回写被拒，新执行者完成后为 succeeded。投递器和 worker 在 broker 重启后排空夹具任务并正常退出。
- 本段为 `4aa4953` 历史观察，当时学生正式交卷返回 201。PR #78 已在后续主干实现正式交卷 202、本人任务、三态恢复和事务评分；最新 H5 与审计证据见验收矩阵，不能用本段旧候选推断当前行为。

补跑 `uv run --locked python scripts/check_pytest.py -q -s tests/integration/test_compose.py -k real_kafka` 退出 0，1 项通过。新增候选正常路径在消费者尚未处理时完成 202 受理并可读 pending，经真实 Kafka 收到记录后取得租约并可读 running，提交结果后可读 succeeded。发件 1 条、结果 1 条、无对应发件的任务 0 条，下一次 relay 无待投递项。故障重投的两条 offset 单列在上面。

## 3.1 收尾复验

在合入 PR #29 的 `d50e91b` 上运行 `CAMPUSCLAW_REAL_CANDIDATES=1 uv run --locked python scripts/check_pytest.py -q -s --tb=short tests/integration/test_compose.py -k 'real_kafka or transactions_without_broker'`，退出 0，2 项通过。普通路径记录合成任务 `bf46319b-2aa3-413f-9736-333e7f7f4ca0`：教师受理 HTTP 202，Location 指向该任务，轮询依次得到 pending、running、succeeded。继承既有回滚、重放断言，新增断言同一事件仅一条成功投递回执。实测发件 1、结果 1、孤儿 0；故障重投两次仍只生效一批。真实课程模型的独立样本用时 2809.68 ms，返回带出处的待审草稿。

本轮历史技术复核完成。其后的 PR #78 已将学生正式交卷改为 202 持久任务；SEC-04 独立批改写入口的课程口径仍由最终验收 1.5 确认。

## 冻结候选 6503c13

2026-12-03，AI 验收员 B 核对冻结提交门禁中实际运行的 MySQL 与 Kafka 集成。评分写入失败时，学生已取得 202 和持久任务；worker 的提交事务回滚，任务仍为 running，正式提交为零，看板均分为空。夹具使任务重新可领取后，同键重试得到原任务。另一路候选题发件写失败时，教师请求返回 503/1500，任务和审计均无新增。候选题事件以不同 offset 重读后，仍只有一道待审草稿和一条任务结果。[同提交门禁作业](https://github.com/WafoeX/CampusClaw-Team/actions/runs/47013855552/job/143938279105#step:7:1) · [评分回滚与重试](https://github.com/WafoeX/CampusClaw-Team/blob/6503c138d4c28fb5bc522129bbc2fe189c0d89f0/tests/integration/teaching_runtime.py#L350-L465) · [发件回滚](https://github.com/WafoeX/CampusClaw-Team/blob/6503c138d4c28fb5bc522129bbc2fe189c0d89f0/tests/integration/teaching_jobs_runtime.py#L338-L352) · [消费重读断言](https://github.com/WafoeX/CampusClaw-Team/blob/6503c138d4c28fb5bc522129bbc2fe189c0d89f0/tests/integration/teaching_jobs_runtime.py#L578-L595)

冻结 arm64 制品的浏览器走查还验证了迟到写入。教师把规则分 0 改为最终分 6，再让原 worker 重复完成该任务。师生视图和看板均保留 6 分，修订事件仅一条。独立批改入口的课程等价判定仍待任课方确认。[冻结候选 SK-02](acceptance-matrix.md#最终验收-44-独立走查) · [课程差异及裁决权限](final-acceptance-readiness.md#课程差异逐项判定)
