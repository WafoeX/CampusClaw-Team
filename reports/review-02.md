# 告警队列采样的规则自审与修复

日期：2026-12-01（Asia/Shanghai）；实施与自审：本会话 Codex；源码候选：`29f7ff75e6a317a8b4ed77954dc0423ed9168798`。当前最终验收负责人为 ricemin0216，独立复验由用户本人担任（本会话指定）。两位人员尚未在本记录签署。

| 项 | 真实记录 |
| --- | --- |
| 手段与对象 | AI 对照 `TeachingJobs.metrics`、既有聚合器和新面板的日志投影；脚本复现 `states={}`、只有running分组、非法类型及负数。 |
| 判据 | L10-N05、AC-B01、TEST-07/12：真实空队列显示0，未采样显示暂无；非法日志不进入指标。 |
| 发现 | 原投影直接读取pending键，真实仓储按已有状态分组，空表没有此键；样本被丢弃，面板误报暂无。 |
| 首次结果 | 新断言先红：1 failed/1 passed，退出1；`reports/alert-console-backlog-red.log`。 |
| 修复 | states必须为字典，缺pending分组时采用与既有聚合器相同的0；缺states、非法类型、负数、布尔值仍拒绝。 |
| 复测 | 告警19项通过；包含既有告警规则的定向41项通过。实际690.31秒演练中从隔离MySQL查询到的积压0进入面板，三个有数据窗口同时显示P95与积压。 |
| 完整门禁 | 本候选 `make check`：621+4+19项通过；`make check-security`：秘密/High/Critical均0。 |
| 结论 | 自动化技术问题已修复；人工意图确认、独立复验与代码合并评审未执行。 |

没有更改告警阈值、数据库业务数据或已有门禁。详见[变更证据](../docs/changes/2026-12-01-add-alert-console.md)和[连续演练](delivery-runtime.md#2026-12-01-连续告警与候选复验)。

## 教师复核

核对首轮日志，`test_AC_B01_empty_backlog_is_measured_zero` 读取本应包含积压数的采样结果时得到 `None`，取值触发 `TypeError`。同轮结果为 `1 failed, 1 passed in 0.03s`。原日志的 SHA-256 为 `d52f4e3461b5c757fb0164f706f130e1500da2e18bf90eb1728c857c704bef17`。在仓库根目录可复跑修复后的[断言](../tests/unit/test_alert_console_drill.py)。

```sh
uv run --locked python scripts/check_pytest.py -q --disable-socket \
  tests/unit/test_alert_console_drill.py::test_AC_B01_empty_backlog_is_measured_zero
```
