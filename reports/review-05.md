# 同伴评审记录｜列表接口慢时应阻断合入

2026-12-06，ricemin0216 在 PR #94 要求补一项验收用例。即使分页 SQL 的 P95 只有 5 ms，只要测验列表 API 的 P95 达到 350 ms，本轮就必须失败。列表接口还承担认证、读取和序列化，教师等待的是这段完整耗时。门槛定在 10 并发的列表 API P95 ≤ 300 ms。[同伴原始意见](https://github.com/WafoeX/CampusClaw-Team/pull/94#pullrequestreview-6208582767) · [压测口径](bench.md#第-11-课合并门禁)

补测同时给出 SQL 与列表 API 两行数据，每行各 120 个样本、零错误、吞吐达标，只有列表 API 超过延迟预算。断言要求门禁拒绝这组数据。在一次性检出中误选 SQL 指标作对照，该断言出现 `DID NOT RAISE`，进程退出 1。按正式代码选取列表 API 时，六项门禁单测通过。[补测提交](https://github.com/WafoeX/CampusClaw-Team/commit/96752687d2cb2bcb27e74886e47797dbaa949a88) · [当次复验记录](../docs/changes/2026-12-06-lesson11-quality-gates.md)

在仓库根目录可单独复跑同伴要求的用例。

```sh
uv run --locked python scripts/check_pytest.py -q --disable-socket \
  tests/unit/test_teaching_bench_gate.py::test_fast_sql_cannot_mask_slow_list_api
```

12 月 7 日 13:20（北京时间），原评审人提交批准。PR 合入 `79a7696` 后，主干 CI 中 10 并发的列表 API 实测 120 次，零错误，P95 为 115.09 ms，成功吞吐为 186.61 次/秒。[PR #94 评审时间线](https://github.com/WafoeX/CampusClaw-Team/pull/94) · [主干压测原始输出](https://github.com/WafoeX/CampusClaw-Team/actions/runs/47755541014/job/146417922521#step:7:1)
