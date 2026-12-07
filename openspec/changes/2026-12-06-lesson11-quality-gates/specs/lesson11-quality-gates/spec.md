## ADDED Requirements

### Requirement: 必需门禁核对公共函数覆盖率和教学查询性能
工程检查 SHALL 在默认 make check 中测量公共模块覆盖率和固定教学负载，任一必需判据失败即非零退出。

#### Scenario: QG-N01 可复核的通过结果
- **WHEN** 在隔离环境运行默认检查且所有阈值达标
- **THEN** 输出各模块覆盖率、查询样本、P95 和成功吞吐并通过

#### Scenario: QG-F01 公共模块覆盖不足
- **WHEN** 任一指定模块实测覆盖率低于 90%
- **THEN** 阻断检查

#### Scenario: QG-F02 查询过慢
- **WHEN** 固定负载查询 P95 超过 300 毫秒
- **THEN** 阻断检查

#### Scenario: QG-F03 成功吞吐不足
- **WHEN** 固定负载成功吞吐低于每秒 40 次
- **THEN** 阻断检查

#### Scenario: QG-F04 缺失真实样本
- **WHEN** 依赖不可用、查询出错或必需样本缺失
- **THEN** 报告失败并阻止通过
