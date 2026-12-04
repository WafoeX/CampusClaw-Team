# 异步教学并发复核

2026-11-13，候选源码 `4aa4953`。使用隔离 MySQL 8.4、Kafka 4.1.2、合成账号和固定模型替身。`uv run --locked python scripts/check_pytest.py -q -s --tb=short tests/integration/test_compose.py -k 'real_kafka or transactions_without_broker'` 退出 0，2 项通过，88.76 秒。

| 手段 | 对象和判据 | 实际 |
| --- | --- | --- |
| 线程屏障、真实 MySQL | 八名学生同时正式交卷，提交和评分各只生效一次 | 8/8 返回 201，8 条有效提交，P95 233.43 ms。同人同键返回原提交，新键返回 409/1401。 |
| 暂停及恢复消费者、读取 Kafka offset | 已提交结果在消费位置重放后仍唯一 | 同事件两次投递、两个 offset、一个成功批次。 |
| 受理与完成独立计时 | 教师发起候选题 | 22 次 202，受理 P95 27.21 ms。完成样本 5531.17 和 71.78 ms，P95 5258.20 ms，较慢样本含故障注入。 |

样本仅支持隔离环境的行为验证。上一轮真实模型结果见[异步教学交付证据](../docs/changes/2026-11-04-add-async-teaching-workflows.md)。

## 冻结候选 6503c13

2026-12-03，AI 验收员 B 将冻结提交与主干门禁的执行范围逐项比对。该次集成与教学浏览器共 19 项通过。并发用例中八名学生同时提交，全部受理为 202，两名 worker 共完成八个任务。数据库有八条正式提交和八条评分结果。同一学生并行重发两次，同键取得原任务及其成功状态，另键返回 409/1401。上表的 201 和 P95 233.43 ms 属于早期同步提交版本，冻结 CI 日志未单列这一批的 P95。[同提交门禁作业](https://github.com/WafoeX/CampusClaw-Team/actions/runs/47013855552/job/143938279105#step:7:1) · [八人提交与双 worker 断言](https://github.com/WafoeX/CampusClaw-Team/blob/6503c138d4c28fb5bc522129bbc2fe189c0d89f0/tests/integration/teaching_runtime.py#L1075-L1147)

本机冻结 arm64 制品另有一次满负载组合检查。四条长流同时占用且 Kafka 停机时，第五名学生的一次正式提交经 13.23 ms 返回 202，worker 完成评分，教师看板显示一份、平均 5 分。单个观测没有 P95。[冻结候选 2.3 运行记录](manual-acceptance.md#冻结候选的项目-ai-验收)
