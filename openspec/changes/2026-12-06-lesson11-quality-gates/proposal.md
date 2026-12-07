## Why

为小组与课程验收人提供可复跑的公共函数覆盖率和教学性能准入。旧方案由人工阅读一次压测，不能阻止后续退化。

## What Changes

在已有必需检查中运行覆盖率与固定负载，保留既有回归和独立安全门禁。

## Capabilities

### New Capabilities
- lesson11-quality-gates：工程验收的度量与阻断。

## Impact

调整开发依赖、Makefile、压测与证据，不涉及业务接口和数据迁移。
