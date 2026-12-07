# 告警登录异常输入的脚本发现与修复

日期：2026-12-01（Asia/Shanghai）；实施与自审：本会话 Codex；源码候选：`29f7ff75e6a317a8b4ed77954dc0423ed9168798`。本记录是实际自动化发现的第二份问题记录，未填写人工批准或独立同伴结论。

| 项 | 真实记录 |
| --- | --- |
| 手段与对象 | 新接收端登录的异常输入检查，传入非ASCII口令并核对HTTP与业务码；复核恒时比较的输入契约。 |
| 判据 | AC-F05、SEC-11、TEST-09/12：身份无效应返回401/1101，不能被误报为存储或服务故障503/1500。 |
| 发现 | 首版向恒时比较传入非ASCII字符串，异常落入统一服务故障分支。实际得到503/1500。 |
| 首次结果 | 保留401/1101断言后用例退出1；`reports/alert-console-input-red.log`。 |
| 修复 | 先拒绝非ASCII口令，再用字节执行恒时比较；保留原输入长度与字段白名单。 |
| 复测 | 初次修复后17项通过；固定候选上41项相关回归、2项真实TLS/浏览器及完整621+4+19项门禁通过。 |
| 安全 | 验证错误响应不含堆栈、秘密；会话独立于接收令牌，注销撤销。实际运行页面与日志加入同候选安全扫描，全部秘密命中0。 |
| 结论 | 技术修复通过；独立复验由用户本人执行，最终验收负责人ricemin0216核对教学意图与课程口径。人工部分仍未执行。 |

详见[完整变更记录](../docs/changes/2026-12-01-add-alert-console.md)。该记录与[队列问题](review-02.md)分别对应不同真实缺陷，不把重复运行次数当作多份独立人工评审。

## 教师复核

核对首轮日志，`test_AC_F02_credentials_cannot_cross_roles` 中的无效口令检查期望 HTTP 401、业务码 1101，实际返回 HTTP 503、业务码 1500，结果为 `1 failed in 0.09s`。原日志的 SHA-256 为 `8d0c69a48628973c296259c9ea816da67a14be5179fef03525dd9f52ca56e1ff`。在仓库根目录可复跑修复后的[断言](../tests/unit/test_alert_console.py)。

```sh
uv run --locked python scripts/check_pytest.py -q --disable-socket \
  tests/unit/test_alert_console.py::test_AC_F02_credentials_cannot_cross_roles
```
